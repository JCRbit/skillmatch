import { useAuth } from '../context/useAuth'
import { CandidateOpportunitiesBoard } from '../components/CandidateOpportunitiesBoard'

export function TalentDashboardPage() {
  const { session } = useAuth()

  return (
    <section className="dashboard-card">
      <p className="eyebrow">Espacio protegido • Rol Talento</p>
      <h1>Panel del Talento</h1>
      <p className="lead">
        Sesión activa como <strong>{session?.email}</strong>. Desde aquí
        explorarás oportunidades alineadas con tus competencias y gestionarás tu
        interés con control de privacidad.
      </p>

      <CandidateOpportunitiesBoard accessToken={session?.accessToken} />
    </section>
  )
}