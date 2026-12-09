import { createHash } from 'node:crypto'
import { expect, test } from '@playwright/test'
import type { APIRequestContext, APIResponse, Browser } from '@playwright/test'

const apiBaseUrl = process.env.SKILLMATCH_E2E_API_URL ?? 'http://127.0.0.1:8000/api/v1'
const password = 'Q01-Only-Synthetic-Password-2026!'

async function expectStatus<T = Record<string, unknown>>(
  response: APIResponse,
  status: number,
): Promise<T> {
  const body = await response.text()
  expect(response.status(), body).toBe(status)
  return body ? (JSON.parse(body) as T) : ({} as T)
}

async function registerAndLogin(
  request: APIRequestContext,
  email: string,
  role: 'talento' | 'empresa',
): Promise<string> {
  const registration = await request.post(`${apiBaseUrl}/auth/register`, {
    data: { email, password, role },
  })
  if (registration.status() !== 409) await expectStatus(registration, 201)
  const login = await expectStatus(
    await request.post(`${apiBaseUrl}/auth/login`, { data: { email, password } }),
    200,
  )
  return login.access_token as string
}

async function createAccounts(request: APIRequestContext, testId: string) {
  // Keep the synthetic identities stable across retries. The CI job provisions a fresh database,
  // and a Playwright retry runs against that same database.
  const runId = createHash('sha256').update(testId).digest('hex').slice(0, 12)
  const candidateEmail = `q01-candidate-${runId}@example.test`
  const companyEmail = `q01-company-${runId}@example.test`
  const companyName = `Q-01 Example Company ${runId.slice(0, 8)}`
  const candidateName = `Q-01 Candidate ${runId.slice(0, 8)}`

  const candidateToken = await registerAndLogin(request, candidateEmail, 'talento')
  const candidateHeaders = { Authorization: `Bearer ${candidateToken}` }
  const candidateProfileResponse = await request.post(`${apiBaseUrl}/candidates/me`, {
    headers: candidateHeaders,
    data: { display_name: candidateName, languages: ['es'] },
  })
  if (candidateProfileResponse.status() === 409) {
    const profile = await expectStatus(
      await request.get(`${apiBaseUrl}/candidates/me`, { headers: candidateHeaders }),
      200,
    )
    expect(profile.display_name).toBe(candidateName)
  } else {
    await expectStatus(candidateProfileResponse, 201)
  }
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
  const companyProfileResponse = await request.post(`${apiBaseUrl}/companies/me`, {
    headers: companyHeaders,
    data: { name: companyName, description: 'Synthetic company for the Q-01 E2E test.' },
  })
  if (companyProfileResponse.status() === 409) {
    const profile = await expectStatus(
      await request.get(`${apiBaseUrl}/companies/me`, { headers: companyHeaders }),
      200,
    )
    expect(profile.name).toBe(companyName)
  } else {
    await expectStatus(companyProfileResponse, 201)
  }
  return { candidateEmail, candidateToken, candidateName, companyEmail, companyToken, companyName, runId }
}

async function signIn(browser: Browser, email: string, roleLabel: string | RegExp) {
  const context = await browser.newContext({
    baseURL: process.env.PLAYWRIGHT_BASE_URL ?? 'http://127.0.0.1:5173',
  })
  await context.addInitScript("localStorage.setItem('skillmatch.locale','es')")
  const page = await context.newPage()
  await page.goto('/login')
  await page.getByLabel(/Correo electr|Email/i).fill(email)
  await page.getByLabel(/Contrase|Password/i).fill(password)
  const loginResponsePromise = page.waitForResponse(
    (response) =>
      response.request().method() === 'POST' && response.url() === `${apiBaseUrl}/auth/login`,
  )
  await page.getByRole('button', { name: /Entrar|Log in|Sign in/i }).click()
  const loginResponse = await loginResponsePromise
  expect(
    loginResponse.status(),
    `Login de ${String(roleLabel)} fall?: ${await loginResponse.text()}`,
  ).toBe(200)
  await expect(page.getByRole('heading', { name: roleLabel })).toBeVisible()
  return { context, page }
}

test('candidate authorizes contact after mutual interest and company sees it', async ({
  browser,
  request,
}, testInfo) => {
  const {
    candidateEmail,
    candidateToken,
    companyEmail,
    companyToken,
    runId,
  } = await createAccounts(request, testInfo.testId)
  const company = await signIn(browser, companyEmail, 'Panel de Empresa')

  try {
    const companyHeaders = { Authorization: `Bearer ${companyToken}` }
    const existingVacancies = await expectStatus<Array<{ id: number; title: string }>>(
      await request.get(`${apiBaseUrl}/jobs`, { headers: companyHeaders }),
      200,
    )
    let vacancy = existingVacancies.find(
      (item) => item.title === `Junior E2E Engineer ${runId.slice(0, 8)}`,
    )
    if (!vacancy) {
      const vacanciesTab = company.page.getByRole('tab', { name: /Vacantes/i })
      if (await vacanciesTab.isVisible().catch(() => false)) {
        await vacanciesTab.click()
      }
      const vacancyResponsePromise = company.page.waitForResponse(
        (response) =>
          response.request().method() === 'POST' && response.url() === `${apiBaseUrl}/jobs`,
      )
      await company.page
        .getByLabel('Título de la vacante *')
        .fill(`Junior E2E Engineer ${runId.slice(0, 8)}`)
      await company.page
        .getByLabel('Descripción y propósito del rol *')
        .fill('Synthetic role for verifying the candidate and company happy path.')
      await company.page.getByLabel('Nuevo requisito esencial').fill('Python')
      await company.page.getByRole('button', { name: 'Añadir esencial' }).click()
      await company.page.getByRole('button', { name: 'Guardar vacante' }).click()
      const vacancyResponse = await vacancyResponsePromise
      expect(vacancyResponse.status()).toBe(201)
      vacancy = (await vacancyResponse.json()) as { id: number; title: string }
      await expect(company.page.getByText('Vacante guardada correctamente.')).toBeVisible()
    }

    const vacancyId = vacancy.id
    const candidateHeaders = { Authorization: `Bearer ${candidateToken}` }
    await expectStatus(
      await request.post(`${apiBaseUrl}/candidates/me/interests`, {
        headers: candidateHeaders,
        data: { vacancy_id: vacancyId },
      }),
      201,
    )

    // The E2E job provisions a brand-new database and reuses this test's deterministic account
    // on retries. Its profile stays id 1; the public self-profile response intentionally omits it.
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
    } | null
    expect(match).not.toBeNull()
    if (!match) throw new Error('The mutual-interest response did not contain a match.')
    expect(match.state).toBe('active')

    await company.page.reload()
    const solicitudesTab = company.page.getByRole('tab', { name: /Solicitudes/i })
    if (await solicitudesTab.isVisible().catch(() => false)) {
      await solicitudesTab.click()
    }
    const companyMatch = company.page
      .locator('.company-mutual-matches .interaction-list__item')
      .filter({ hasText: vacancy.title })
    if (!match.contact_released) {
      expect(match.contact).toBeNull()
      await expect(
        companyMatch.getByText(
          /Interés mutuo\. El contacto aparecerá cuando el candidato lo autorice\./,
        ),
      ).toBeVisible()
      await expect(companyMatch.getByRole('link', { name: candidateEmail })).toHaveCount(0)
    }

    const candidate = await signIn(browser, candidateEmail, /Mi perfil|Crear perfil|Panel del Talento/)
    try {
      const matchesTab = candidate.page.getByRole('tab', { name: /Matches y solicitudes/i })
      if (await matchesTab.isVisible().catch(() => false)) {
        await matchesTab.click()
      }
      const candidateMatch = candidate.page
        .locator('.interaction-list__item')
        .filter({ hasText: `Oportunidad #${vacancyId}` })
      if (!match.contact_released) {
        await expect(candidateMatch.getByRole('link', { name: companyEmail })).toHaveCount(0)
        await candidateMatch
          .getByRole('button', { name: 'Autorizar compartir mi contacto' })
          .click()
      }
      await expect(candidateMatch.getByRole('link', { name: companyEmail })).toBeVisible()

      await company.page.reload()
      const solicitudesTabAfter = company.page.getByRole('tab', { name: /Solicitudes/i })
      if (await solicitudesTabAfter.isVisible().catch(() => false)) {
        await solicitudesTabAfter.click()
      }
      await expect(companyMatch.getByRole('link', { name: candidateEmail })).toBeVisible()
    } finally {
      await candidate.context.close()
    }
  } finally {
    await company.context.close()
  }
})
