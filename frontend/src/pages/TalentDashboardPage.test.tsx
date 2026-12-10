// @vitest-environment jsdom
import {
  cleanup,
  render,
  screen,
  waitFor,
} from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { MemoryRouter } from 'react-router-dom'
import {
  afterEach,
  beforeEach,
  describe,
  expect,
  it,
  vi,
} from 'vitest'
import {
  CandidateApiError,
  createCandidateProfile,
  createCandidateSkill,
  deleteCandidateSkill,
  getCandidateCrossFunctionalDeclaration,
  getCandidateProfile,
  listCandidateSkills,
  saveCandidateCrossFunctionalDeclaration,
  setCandidateConsent,
  updateCandidateProfile,
  updateCandidateSkill,
  updateCandidateVisibility,
  type CandidateCrossFunctionalDeclaration,
  type CandidateCrossFunctionalDeclarationUpdate,
  type CandidateProfile,
  type CandidateSkill,
} from '../api/candidates'
import {
  listCandidateCompanyInterests,
  listCandidateMatches,
  releaseMatchContact,
} from '../api/interactions'
import { useAuth } from '../context/useAuth'
import { TalentDashboardPage } from './TalentDashboardPage'

const renderTalentDashboard = () =>
  render(
    <MemoryRouter>
      <TalentDashboardPage />
    </MemoryRouter>,
  )

vi.mock('../api/candidates', async (importOriginal) => {
  const actual = await importOriginal<typeof import('../api/candidates')>()

  return {
    ...actual,
    getCandidateProfile: vi.fn(),
    createCandidateProfile: vi.fn(),
    updateCandidateProfile: vi.fn(),
    listCandidateSkills: vi.fn(),
    createCandidateSkill: vi.fn(),
    updateCandidateSkill: vi.fn(),
    deleteCandidateSkill: vi.fn(),
    updateCandidateVisibility: vi.fn(),
    setCandidateConsent: vi.fn(),
    getCandidateCrossFunctionalDeclaration: vi.fn(),
    saveCandidateCrossFunctionalDeclaration: vi.fn(),
  }
})

vi.mock('../api/interactions', () => ({
  listCandidateCompanyInterests: vi.fn().mockResolvedValue([]),
  listCandidateMatches: vi.fn(),
  releaseMatchContact: vi.fn(),
  listCandidateInterests: vi.fn().mockResolvedValue([]),
  createCandidateInterest: vi.fn(),
  withdrawCandidateInterest: vi.fn(),
}))

vi.mock('../api/candidateMatching', () => ({
  listReferenceRoleProfiles: vi.fn().mockResolvedValue([]),
  fetchCandidateEvidenceSnapshot: vi.fn().mockResolvedValue({
    confirmedEvidenceSkills: [],
    evidenceLabelsBySkill: {},
    declaredSkills: [],
  }),
  evaluateRoleProfileCard: vi.fn(),
  MAX_COMPARED_ROLE_CARDS: 3,
}))

vi.mock('../api/vacancies', () => ({
  listOpenVacancies: vi.fn().mockResolvedValue([]),
}))

vi.mock('../context/useAuth', () => ({
  useAuth: vi.fn(),
}))

const profile: CandidateProfile = {
  display_name: 'Ana Developer',
  summary: 'Desarrolladora junior',
  city: 'Madrid',
  languages: ['es', 'en'],
  preferences: {
    work_modes: ['remote'],
    contract_types: ['full_time'],
    preferred_locations: ['Madrid'],
    interests: ['Backend'],
  },
  visibility: {
    discoverable: false,
    show_location: false,
  },
  created_at: '2026-12-01T10:00:00Z',
  updated_at: '2026-12-01T10:00:00Z',
}

const skill: CandidateSkill = {
  id: 1,
  name: 'Python',
  level: 'intermediate',
  created_at: '2026-12-01T10:00:00Z',
  updated_at: '2026-12-01T10:00:00Z',
}

const declaration: CandidateCrossFunctionalDeclaration = {
  id: 1,
  situation_response:
    'Organicé un proyecto académico y distribuí las tareas para cumplir el plazo.',
  collaboration_response:
    'Colaboré con otras personas, aprendí a coordinar tareas y a adaptarme a cambios.',
  created_at: '2026-12-01T10:00:00Z',
  updated_at: '2026-12-01T10:00:00Z',
}

const accessToken = 'token-de-prueba'
const pendingMatch = {
  id: 8,
  candidate_id: 3,
  company_id: 4,
  vacancy_id: 12,
  state: 'active' as const,
  contact_released: false,
  created_at: '2026-12-01T10:00:00Z',
  closed_at: null,
  contact: null,
}

afterEach(() => {
  cleanup()
})

describe('TalentDashboardPage (F-02)', () => {
  beforeEach(() => {
    vi.mocked(useAuth).mockReturnValue({
      session: {
        accessToken,
        tokenType: 'bearer',
        email: 'ana@talento.es',
        role: 'talento',
      },
    } as ReturnType<typeof useAuth>)

    vi.mocked(getCandidateProfile).mockReset()
    vi.mocked(createCandidateProfile).mockReset()
    vi.mocked(updateCandidateProfile).mockReset()
    vi.mocked(listCandidateSkills).mockReset()
    vi.mocked(createCandidateSkill).mockReset()
    vi.mocked(updateCandidateSkill).mockReset()
    vi.mocked(deleteCandidateSkill).mockReset()
    vi.mocked(updateCandidateVisibility).mockReset()
    vi.mocked(setCandidateConsent).mockResolvedValue({
      purpose: 'discovery',
      granted: true,
      granted_at: null,
      revoked_at: null,
      policy_version: null,
    })
    vi.mocked(getCandidateCrossFunctionalDeclaration).mockReset()
    vi.mocked(saveCandidateCrossFunctionalDeclaration).mockReset()

    vi.mocked(getCandidateCrossFunctionalDeclaration).mockResolvedValue(null)
    vi.mocked(listCandidateMatches).mockReset()
    vi.mocked(listCandidateCompanyInterests).mockReset()
    vi.mocked(releaseMatchContact).mockReset()

    vi.mocked(listCandidateSkills).mockResolvedValue([])
    vi.mocked(listCandidateMatches).mockResolvedValue([])
    vi.mocked(listCandidateCompanyInterests).mockResolvedValue([])
  })

  it('muestra el formulario de creación cuando el perfil todavía no existe', async () => {
    vi.mocked(getCandidateProfile).mockRejectedValue(
      new CandidateApiError('No existe el perfil', 404),
    )

    renderTalentDashboard()
    await userEvent.click(await screen.findByRole('tab', { name: /mi perfil/i }))

    expect(
      await screen.findByRole('heading', { name: /crear perfil/i }),
    ).toBeInTheDocument()

    expect(screen.getByLabelText(/nombre público/i)).toBeInTheDocument()
  })

  it('carga y muestra los datos del perfil existente', async () => {
    vi.mocked(getCandidateProfile).mockResolvedValue(profile)

    renderTalentDashboard()
    await userEvent.click(await screen.findByRole('tab', { name: /mi perfil/i }))

    expect(
      await screen.findByDisplayValue('Ana Developer'),
    ).toBeInTheDocument()

    expect(
      screen.getByDisplayValue('Desarrolladora junior'),
    ).toBeInTheDocument()

    expect(screen.getByDisplayValue('Madrid')).toBeInTheDocument()
    const profileActions = screen.getByRole('navigation', {
      name: 'Acciones adicionales del perfil',
    })
    expect(profileActions).toContainElement(
      screen.getByRole('link', { name: 'Mis proyectos y evidencias' }),
    )
    expect(profileActions).toContainElement(
      screen.getByRole('link', { name: 'Practicar entrevista' }),
    )
    expect(listCandidateSkills).toHaveBeenCalledWith(accessToken)
  })

  it('carga y muestra la declaración transversal existente', async () => {
    vi.mocked(getCandidateProfile).mockResolvedValue(profile)
    vi.mocked(getCandidateCrossFunctionalDeclaration).mockResolvedValue(
      declaration,
    )

    renderTalentDashboard()

    await userEvent.click(await screen.findByRole('tab', { name: /mi perfil/i }))

    expect(
      await screen.findByDisplayValue(declaration.situation_response),
    ).toBeInTheDocument()

    expect(
      screen.getByDisplayValue(declaration.collaboration_response),
    ).toBeInTheDocument()

    expect(screen.getByText('Declaración')).toBeInTheDocument()
  })

  it('actualiza las dos respuestas de la declaración transversal', async () => {
    const user = userEvent.setup()

    const payload: CandidateCrossFunctionalDeclarationUpdate = {
      situation_response: 'Organicé un proyecto y coordiné sus tareas.',
      collaboration_response: 'Colaboré con el equipo y aprendí a adaptarme.',
    }

    vi.mocked(getCandidateProfile).mockResolvedValue(profile)
    vi.mocked(getCandidateCrossFunctionalDeclaration).mockResolvedValue(
      declaration,
    )
    vi.mocked(saveCandidateCrossFunctionalDeclaration).mockResolvedValue({
      ...declaration,
      ...payload,
    })

    renderTalentDashboard()

    await user.click(await screen.findByRole('tab', { name: /mi perfil/i }))

    const situation = await screen.findByDisplayValue(
      declaration.situation_response,
    )
    const collaboration = screen.getByDisplayValue(
      declaration.collaboration_response,
    )

    await user.clear(situation)
    await user.type(situation, payload.situation_response)

    await user.clear(collaboration)
    await user.type(collaboration, payload.collaboration_response)

    await user.click(
      screen.getByRole('button', { name: /actualizar declaración/i }),
    )

    await waitFor(() => {
      expect(saveCandidateCrossFunctionalDeclaration).toHaveBeenCalledWith(
        payload,
        accessToken,
      )
    })

    expect(
      await screen.findByText('Declaración guardada correctamente.'),
    ).toBeInTheDocument()
  })

  it('crea una declaración cuando todavía no existe', async () => {
    const user = userEvent.setup()

    const payload: CandidateCrossFunctionalDeclarationUpdate = {
      situation_response: 'Organicé una actividad académica.',
      collaboration_response: 'Colaboré con otras personas y aprendí a coordinarme.',
    }

    vi.mocked(getCandidateProfile).mockResolvedValue(profile)
    vi.mocked(getCandidateCrossFunctionalDeclaration).mockResolvedValue(null)
    vi.mocked(saveCandidateCrossFunctionalDeclaration).mockResolvedValue({
      ...declaration,
      ...payload,
    })

    renderTalentDashboard()

    await user.click(await screen.findByRole('tab', { name: /mi perfil/i }))

    await user.type(
      await screen.findByLabelText(/piensa en una situación fuera de un empleo tecnológico/i),
      payload.situation_response,
    )
    await user.type(
      screen.getByLabelText(/durante esa experiencia/i),
      payload.collaboration_response,
    )

    await user.click(
      screen.getByRole('button', { name: /guardar declaración/i }),
    )

    await waitFor(() => {
      expect(saveCandidateCrossFunctionalDeclaration).toHaveBeenCalledWith(
        payload,
        accessToken,
      )
    })

    expect(
      await screen.findByText('Declaración guardada correctamente.'),
    ).toBeInTheDocument()
  })

  it('muestra un error si la carga falla por un motivo distinto de 404', async () => {
    vi.mocked(getCandidateProfile).mockRejectedValue(
      new CandidateApiError('No autorizado', 401),
    )

    renderTalentDashboard()
    await userEvent.click(await screen.findByRole('tab', { name: /mi perfil/i }))

    await waitFor(() => {
      expect(screen.getByRole('alert')).toHaveTextContent('No autorizado')
    })

    expect(
      screen.queryByRole('heading', { name: /crear perfil/i }),
    ).not.toBeInTheDocument()
  })

  it('crea un perfil y normaliza los datos del formulario', async () => {
    const user = userEvent.setup()

    vi.mocked(getCandidateProfile).mockRejectedValue(
      new CandidateApiError('No existe el perfil', 404),
    )
    vi.mocked(createCandidateProfile).mockResolvedValue(profile)

    renderTalentDashboard()
    await userEvent.click(await screen.findByRole('tab', { name: /mi perfil/i }))

    await user.type(
      await screen.findByLabelText(/nombre público/i),
      'Ana Developer',
    )
    await user.type(
      screen.getByLabelText(/descripción/i),
      '  Desarrolladora junior  ',
    )
    await user.type(
      screen.getByLabelText(/ciudad/i),
      '  Madrid  ',
    )
    await user.type(
      screen.getByLabelText(/idiomas/i),
      ' ES, EN ',
    )

    await user.click(screen.getByRole('button', { name: /crear perfil/i }))

    await waitFor(() => {
      expect(createCandidateProfile).toHaveBeenCalledWith(
        {
          display_name: 'Ana Developer',
          summary: 'Desarrolladora junior',
          city: 'Madrid',
          languages: ['es', 'en'],
        },
        accessToken,
      )
    })

    expect(updateCandidateProfile).not.toHaveBeenCalled()

    expect(
      await screen.findByText('Perfil guardado correctamente.'),
    ).toHaveTextContent('Perfil guardado correctamente.')

    expect(
      screen.getByRole('heading', { name: /mi perfil/i }),
    ).toBeInTheDocument()
  })

  it('actualiza un perfil existente sin crear uno nuevo', async () => {
    const user = userEvent.setup()

    vi.mocked(getCandidateProfile).mockResolvedValue(profile)
    vi.mocked(updateCandidateProfile).mockResolvedValue({
      ...profile,
      display_name: 'Ana Developer Updated',
      city: 'Barcelona',
    })

    renderTalentDashboard()
    await userEvent.click(await screen.findByRole('tab', { name: /mi perfil/i }))

    const nameInput = await screen.findByLabelText(/nombre público/i)
    const cityInput = screen.getByLabelText(/ciudad/i)

    await user.clear(nameInput)
    await user.type(nameInput, 'Ana Developer Updated')

    await user.clear(cityInput)
    await user.type(cityInput, 'Barcelona')

    await user.click(
      screen.getByRole('button', { name: /guardar cambios/i }),
    )

    await waitFor(() => {
      expect(updateCandidateProfile).toHaveBeenCalledWith(
        {
          display_name: 'Ana Developer Updated',
          summary: 'Desarrolladora junior',
          city: 'Barcelona',
          languages: ['es', 'en'],
        },
        accessToken,
      )
    })

    expect(createCandidateProfile).not.toHaveBeenCalled()

    expect(
      await screen.findByText('Perfil guardado correctamente.'),
    ).toHaveTextContent('Perfil guardado correctamente.')

    expect(
      screen.getByDisplayValue('Ana Developer Updated'),
    ).toBeInTheDocument()

    expect(screen.getByDisplayValue('Barcelona')).toBeInTheDocument()
  })

  it('carga y muestra las skills declaradas', async () => {
    vi.mocked(getCandidateProfile).mockResolvedValue(profile)
    vi.mocked(listCandidateSkills).mockResolvedValue([skill])

    renderTalentDashboard()
    await userEvent.click(await screen.findByRole('tab', { name: /mi perfil/i }))

    expect((await screen.findAllByText('Python')).length).toBeGreaterThan(0)
    expect(screen.getAllByText('Intermedio').length).toBeGreaterThan(0)
  })

  it('crea una skill con su nivel declarado', async () => {
    const user = userEvent.setup()

    vi.mocked(getCandidateProfile).mockResolvedValue(profile)
    vi.mocked(createCandidateSkill).mockResolvedValue(skill)

    renderTalentDashboard()
    await userEvent.click(await screen.findByRole('tab', { name: /mi perfil/i }))

    await screen.findByRole('heading', { name: /mis skills/i })

    await user.type(screen.getByLabelText(/nombre de la skill/i), 'Python')
    await user.selectOptions(
      screen.getByLabelText(/nivel declarado/i),
      'intermediate',
    )

    await user.click(screen.getByRole('button', { name: /añadir skill/i }))

    await waitFor(() => {
      expect(createCandidateSkill).toHaveBeenCalledWith(
        { name: 'Python', level: 'intermediate' },
        accessToken,
      )
    })

    expect((await screen.findAllByText('Python')).length).toBeGreaterThan(0)
    expect(await screen.findByText('Skill añadida correctamente.')).toBeInTheDocument()
  })

  it('edita una skill existente', async () => {
    const user = userEvent.setup()

    vi.mocked(getCandidateProfile).mockResolvedValue(profile)
    vi.mocked(listCandidateSkills).mockResolvedValue([skill])
    vi.mocked(updateCandidateSkill).mockResolvedValue({
      ...skill,
      name: 'Python avanzado',
      level: 'advanced',
    })

    renderTalentDashboard()
    await userEvent.click(await screen.findByRole('tab', { name: /mi perfil/i }))

    await screen.findAllByText('Python')
    await user.click(screen.getByRole('button', { name: 'Editar Python' }))

    const nameInput = screen.getByLabelText(/nombre de la skill/i)

    await user.clear(nameInput)
    await user.type(nameInput, 'Python avanzado')
    await user.selectOptions(
      screen.getByLabelText(/nivel declarado/i),
      'advanced',
    )

    await user.click(screen.getByRole('button', { name: /guardar skill/i }))

    await waitFor(() => {
      expect(updateCandidateSkill).toHaveBeenCalledWith(
        1,
        { name: 'Python avanzado', level: 'advanced' },
        accessToken,
      )
    })

    expect(await screen.findByText('Python avanzado')).toBeInTheDocument()
    expect(await screen.findByText('Skill actualizada correctamente.')).toBeInTheDocument()
  })

  it('elimina una skill después de confirmar la acción', async () => {
    const user = userEvent.setup()

    vi.mocked(getCandidateProfile).mockResolvedValue(profile)
    vi.mocked(listCandidateSkills).mockResolvedValue([skill])
    vi.mocked(deleteCandidateSkill).mockResolvedValue(undefined)

    vi.spyOn(window, 'confirm').mockReturnValue(true)

    renderTalentDashboard()
    await userEvent.click(await screen.findByRole('tab', { name: /mi perfil/i }))

    await screen.findAllByText('Python')
    await user.click(screen.getByRole('button', { name: /eliminar/i }))

    await waitFor(() => {
      expect(deleteCandidateSkill).toHaveBeenCalledWith(1, accessToken)
    })

    expect(await screen.findByText('Skill eliminada correctamente.')).toBeInTheDocument()
    expect(screen.queryByRole('button', { name: 'Editar Python' })).not.toBeInTheDocument()
  })

  it('muestra un error si falla la creación de una skill', async () => {
    const user = userEvent.setup()

    vi.mocked(getCandidateProfile).mockResolvedValue(profile)
    vi.mocked(createCandidateSkill).mockRejectedValue(
      new CandidateApiError('Skill no válida', 422),
    )

    renderTalentDashboard()
    await userEvent.click(await screen.findByRole('tab', { name: /mi perfil/i }))

    await screen.findByRole('heading', { name: /mis skills/i })

    await user.type(screen.getByLabelText(/nombre de la skill/i), 'Python')
    await user.click(screen.getByRole('button', { name: /añadir skill/i }))

    expect(await screen.findByText('Skill no válida')).toBeInTheDocument()
  })

  it('guarda ambos valores de visibilidad', async () => {
    const user = userEvent.setup()

    vi.mocked(getCandidateProfile).mockResolvedValue(profile)
    vi.mocked(updateCandidateVisibility).mockResolvedValue({
      discoverable: true,
      show_location: true,
    })

    renderTalentDashboard()
    await userEvent.click(await screen.findByRole('tab', { name: /mi perfil/i }))

    const discoverable = await screen.findByRole('checkbox', {
      name: /permitir que las empresas descubran mi perfil/i,
    })
    const location = screen.getByRole('checkbox', {
      name: /mostrar mi ubicación/i,
    })

    await user.click(discoverable)
    await user.click(location)
    await user.click(
      screen.getByRole('button', { name: /guardar visibilidad/i }),
    )

    await waitFor(() => {
      expect(updateCandidateVisibility).toHaveBeenCalledWith(
        { discoverable: true, show_location: true },
        accessToken,
      )
    })

    expect(
      await screen.findByText(
        'Preferencias de visibilidad guardadas correctamente.',
      ),
    ).toBeInTheDocument()
  })

  it('conserva los valores de visibilidad devueltos por el servidor', async () => {
    const user = userEvent.setup()

    vi.mocked(getCandidateProfile).mockResolvedValue(profile)
    vi.mocked(updateCandidateVisibility).mockResolvedValue({
      discoverable: true,
      show_location: false,
    })

    renderTalentDashboard()
    await userEvent.click(await screen.findByRole('tab', { name: /mi perfil/i }))

    const discoverable = await screen.findByRole('checkbox', {
      name: /permitir que las empresas descubran mi perfil/i,
    })
    const location = screen.getByRole('checkbox', {
      name: /mostrar mi ubicación/i,
    })

    await user.click(discoverable)
    await user.click(location)
    await user.click(
      screen.getByRole('button', { name: /guardar visibilidad/i }),
    )

    await waitFor(() => {
      expect(discoverable).toBeChecked()
      expect(location).not.toBeChecked()
    })

    expect(
      screen.getByText(
        'Preferencias de visibilidad guardadas correctamente.',
      ),
    ).toBeInTheDocument()
  })

  it('muestra un error cuando falla el guardado de visibilidad', async () => {
    const user = userEvent.setup()

    vi.mocked(getCandidateProfile).mockResolvedValue(profile)
    vi.mocked(updateCandidateVisibility).mockRejectedValue(
      new CandidateApiError('No se pudo actualizar la visibilidad', 500),
    )

    renderTalentDashboard()
    await userEvent.click(await screen.findByRole('tab', { name: /mi perfil/i }))

    const discoverable = await screen.findByRole('checkbox', {
      name: /permitir que las empresas descubran mi perfil/i,
    })

    await user.click(discoverable)
    await user.click(
      screen.getByRole('button', { name: /guardar visibilidad/i }),
    )

    expect(
      await screen.findByText('No se pudo actualizar la visibilidad'),
    ).toBeInTheDocument()

    expect(updateCandidateVisibility).toHaveBeenCalledWith(
      { discoverable: true, show_location: false },
      accessToken,
    )
  })

  it('enlaza con la página de proyectos y evidencias', async () => {
    vi.mocked(getCandidateProfile).mockResolvedValue(profile)

    renderTalentDashboard()
    await userEvent.click(await screen.findByRole('tab', { name: /mi perfil/i }))

    expect(
      await screen.findByRole('link', { name: /mis proyectos y evidencias/i }),
    ).toHaveAttribute('href', '/talento/proyectos')
  })

  it('permite autorizar explícitamente el contacto para un match mutuo', async () => {
    const user = userEvent.setup()

    vi.mocked(getCandidateProfile).mockRejectedValue(
      new CandidateApiError('No existe el perfil', 404),
    )
    vi.mocked(listCandidateMatches).mockResolvedValue([pendingMatch])
    vi.mocked(releaseMatchContact).mockResolvedValue({
      ...pendingMatch,
      contact_released: true,
      contact: {
        name: 'SkillMatch Labs',
        email: 'team@example.test',
      },
    })

    renderTalentDashboard()
    await userEvent.click(await screen.findByRole('tab', { name: /matches/i }))

    await user.click(
      await screen.findByRole('button', {
        name: 'Autorizar compartir mi contacto',
      }),
    )

    expect(
      await screen.findByRole('link', { name: 'team@example.test' }),
    ).toBeInTheDocument()

    expect(releaseMatchContact).toHaveBeenCalledWith(
      accessToken,
      pendingMatch.id,
    )
  })

  it('muestra el interés unilateral de una empresa sin identidad ni contacto', async () => {
    vi.mocked(getCandidateProfile).mockRejectedValue(
      new CandidateApiError('No existe el perfil', 404),
    )
    vi.mocked(listCandidateCompanyInterests).mockResolvedValue([{
      vacancy_id: 7,
      vacancy_title: 'Backend developer',
      state: 'active',
      created_at: '2026-12-10T10:00:00Z',
    }])

    renderTalentDashboard()
    await userEvent.click(await screen.findByRole('tab', { name: /matches/i }))

    expect(await screen.findByText('Backend developer')).toBeInTheDocument()
    expect(screen.getByText(/La empresa está interesada en tu perfil/)).toBeInTheDocument()
    expect(screen.queryByText('team@example.test')).not.toBeInTheDocument()
  })

  it('no muestra el contacto antes de que el candidato dé permiso', async () => {
    vi.mocked(getCandidateProfile).mockRejectedValue(
      new CandidateApiError('No existe el perfil', 404),
    )
    vi.mocked(listCandidateMatches).mockResolvedValue([pendingMatch])

    renderTalentDashboard()
    await userEvent.click(await screen.findByRole('tab', { name: /matches/i }))

    expect(
      await screen.findByText(/Hay interés mutuo/),
    ).toBeInTheDocument()

    expect(screen.queryByText('team@example.test')).not.toBeInTheDocument()
  })
})
