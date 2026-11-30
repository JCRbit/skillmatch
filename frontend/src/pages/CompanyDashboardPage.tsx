import { useState } from 'react'
import { createCompanyVacancy } from '../api/vacancies'
import { VacancyForm } from '../components/VacancyForm'
import { useAuth } from '../context/useAuth'
import type { VacancyCreatePayload, VacancyRecord } from '../types/vacancy'

export function CompanyDashboardPage() {
  const { session } = useAuth()
  const [isSubmitting, setIsSubmitting] = useState(false)
  const [createdVacancies, setCreatedVacancies] = useState<VacancyRecord[]>([])

  async function handleCreateVacancy(payload: VacancyCreatePayload) {
    setIsSubmitting(true)
    try {
      const created = await createCompanyVacancy(payload, session?.accessToken)
      setCreatedVacancies((prev) => [created, ...prev])
    } finally {
      setIsSubmitting(false)
    }
  }

  return (
    <section className="dashboard-card">
      <p className="eyebrow">Espacio protegido • Rol Empresa</p>
      <h1>Panel de Empresa</h1>
      <p className="lead">
        Sesión activa como <strong>{session?.email}</strong>. Desde aquí
        publicarás vacantes y revisarás el matching auditable de candidatos.
      </p>

      <h2>Publicar nueva vacante</h2>
      <VacancyForm onSubmitVacancy={handleCreateVacancy} isSubmitting={isSubmitting} />

      {createdVacancies.length > 0 && (
        <div className="created-vacancies-list" aria-label="Vacantes publicadas en esta sesion">
          <h3>Vacantes creadas ({createdVacancies.length})</h3>
          <ul>
            {createdVacancies.map((vacancy) => (
              <li key={vacancy.id}>
                <strong>{vacancy.title}</strong> ({vacancy.seniority} · {vacancy.work_mode} ·{' '}
                {vacancy.status})
              </li>
            ))}
          </ul>
        </div>
      )}
    </section>
  )
}
