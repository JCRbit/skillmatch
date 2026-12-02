import { randomUUID } from 'node:crypto'
import { expect, test } from '@playwright/test'
import type { APIRequestContext, APIResponse, Browser } from '@playwright/test'

const apiBaseUrl = process.env.SKILLMATCH_E2E_API_URL ?? 'http://127.0.0.1:8000/api/v1'
const password = 'Q01-Only-Synthetic-Password-2026!'

async function expectStatus(response: APIResponse, status: number): Promise<Record<string, unknown>> {
  const body = await response.text()
  expect(response.status(), body).toBe(status)
  return body ? (JSON.parse(body) as Record<string, unknown>) : {}
}

async function registerAndLogin(
  request: APIRequestContext,
  email: string,
  role: 'talento' | 'empresa',
): Promise<string> {
  await expectStatus(
    await request.post(`${apiBaseUrl}/auth/register`, {
      data: { email, password, role },
    }),
    201,
  )
  const login = await expectStatus(
    await request.post(`${apiBaseUrl}/auth/login`, { data: { email, password } }),
    200,
  )
  return login.access_token as string
}

async function createAccounts(request: APIRequestContext) {
  const runId = randomUUID()
  const candidateEmail = `q01-candidate-${runId}@example.test`
  const companyEmail = `q01-company-${runId}@example.test`
  const companyName = `Q-01 Example Company ${runId.slice(0, 8)}`

  const candidateToken = await registerAndLogin(request, candidateEmail, 'talento')
  const candidateHeaders = { Authorization: `Bearer ${candidateToken}` }
  await expectStatus(
    await request.post(`${apiBaseUrl}/candidates/me`, {
      headers: candidateHeaders,
      data: { display_name: `Q-01 Candidate ${runId.slice(0, 8)}`, languages: ['es'] },
    }),
    201,
  )
  await expectStatus(
    await request.put(`${apiBaseUrl}/candidates/me/consents/discovery`, {
      headers: candidateHeaders,
      data: { granted: true },
    }),
    200,
  )
  await expectStatus(
    await request.put(`${apiBaseUrl}/candidates/me/visibility`, {
      headers: candidateHeaders,
      data: { discoverable: true, show_location: false },
    }),
    200,
  )

  const companyToken = await registerAndLogin(request, companyEmail, 'empresa')
  const companyHeaders = { Authorization: `Bearer ${companyToken}` }
  await expectStatus(
    await request.post(`${apiBaseUrl}/companies/me`, {
      headers: companyHeaders,
      data: { name: companyName, description: 'Synthetic company for the Q-01 E2E test.' },
    }),
    201,
  )
  return { candidateEmail, candidateToken, companyEmail, companyToken, runId }
}

async function signIn(browser: Browser, email: string, roleLabel: string) {
  const context = await browser.newContext()
  const page = await context.newPage()
  await page.goto('/login')
  await page.getByLabel('Correo electrónico').fill(email)
  await page.getByLabel('Contraseña').fill(password)
  await page.getByRole('button', { name: 'Entrar' }).click()
  await expect(page.getByRole('heading', { name: roleLabel })).toBeVisible()
  return { context, page }
}

test('candidate authorizes contact after mutual interest and company sees it', async ({
  browser,
  request,
}) => {
  const { candidateEmail, candidateToken, companyEmail, companyToken, runId } = await createAccounts(request)
  const company = await signIn(browser, companyEmail, 'Panel de Empresa')

  try {
    const vacancyResponsePromise = company.page.waitForResponse(
      (response) =>
        response.request().method() === 'POST' && response.url() === `${apiBaseUrl}/jobs`,
    )
    await company.page.getByLabel('Titulo de la vacante *').fill(`Junior E2E Engineer ${runId.slice(0, 8)}`)
    await company.page
      .getByLabel('Descripcion y proposito del rol *')
      .fill('Synthetic role for verifying the candidate and company happy path.')
    await company.page.getByLabel('Nuevo requisito esencial').fill('Python')
    await company.page.getByRole('button', { name: 'Anadir esencial' }).click()
    await company.page.getByRole('button', { name: 'Guardar vacante' }).click()
    const vacancyResponse = await vacancyResponsePromise
    expect(vacancyResponse.status()).toBe(201)
    const vacancy = (await vacancyResponse.json()) as { id: number }
    await expect(company.page.getByText('Vacante guardada correctamente.')).toBeVisible()

    const vacancyId = vacancy.id as number
    const candidateHeaders = { Authorization: `Bearer ${candidateToken}` }
    const companyHeaders = { Authorization: `Bearer ${companyToken}` }
    await expectStatus(
      await request.post(`${apiBaseUrl}/candidates/me/interests`, {
        headers: candidateHeaders,
        data: { vacancy_id: vacancyId },
      }),
      201,
    )

    // The E2E job provisions a brand-new PostgreSQL database and this scenario creates its only
    // candidate profile. The public self-profile response intentionally omits its internal id.
    const companyInterest = await expectStatus(
      await request.post(`${apiBaseUrl}/companies/me/interests`, {
        headers: companyHeaders,
        data: { vacancy_id: vacancyId, candidate_id: 1 },
      }),
      201,
    )
    const match = companyInterest.match as {
      state?: string
      contact_released?: boolean
      contact?: unknown
    }
    expect(match).toMatchObject({ state: 'active', contact_released: false, contact: null })

    await company.page.reload()
    await expect(
      company.page.getByText(
        'Interés mutuo · esperando autorización del candidato para compartir sus datos.',
      ),
    ).toBeVisible()
    await expect(company.page.getByRole('link', { name: candidateEmail })).toHaveCount(0)

    const candidate = await signIn(browser, candidateEmail, 'Panel del Talento')
    try {
      await expect(candidate.page.getByRole('link', { name: companyEmail })).toHaveCount(0)
      await candidate.page
        .getByRole('button', { name: 'Autorizar compartir mi contacto' })
        .click()
      await expect(candidate.page.getByRole('link', { name: companyEmail })).toBeVisible()

      await company.page.reload()
      await expect(company.page.getByRole('link', { name: candidateEmail })).toBeVisible()
    } finally {
      await candidate.context.close()
    }
  } finally {
    await company.context.close()
  }
})
