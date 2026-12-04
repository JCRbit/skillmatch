import { Link } from 'react-router-dom'
import { useAuth } from '../context/useAuth'

export function HomePage() {
  const { isAuthenticated, session } = useAuth()

  return (
    <div className="landing">
      <section className="landing-hero">
        <div className="landing-hero__content">
          <p className="eyebrow">Matching auditable por competencias</p>
          <h1>Conecta talento junior con <span className="text-accent">oportunidades reales</span></h1>
          <p className="lead">
            Habilidades demostradas, explicaciones claras y privacidad por defecto.
          </p>

          <div className="hero-actions">
            {isAuthenticated && session ? (
              <Link
                to={session.role === 'empresa' ? '/empresa' : '/talento'}
                className="btn btn--primary"
              >
                Ir a mi panel
              </Link>
            ) : (
              <>
                <Link to="/register?role=talento" className="btn btn--primary">
                  Soy talento
                </Link>
                <Link to="/register?role=empresa" className="btn btn--secondary">
                  Soy empresa
                </Link>
                <Link to="/login" className="btn btn--ghost">
                  Ya tengo cuenta
                </Link>
              </>
            )}
          </div>

          <div className="landing-trust">
            <span>Sin decisiones automáticas</span>
            <span>Evidencia verificable</span>
            <span>Privacidad por defecto</span>
          </div>
        </div>

        <div className="landing-hero__visual" aria-hidden="true">
          <img src="/hero-illustration.png" alt="" className="landing-hero__image landing-hero__image--logo" />
          <div className="landing-hero__overlay" />
        </div>
      </section>

      <section className="landing-section">
        <div className="role-grid">
          <article className="info-card landing-card">
            <p className="eyebrow">Talento</p>
            <h2>Muestra lo que sabes hacer</h2>
            <p>Perfil por competencias y evidencias. Descubre vacantes alineadas con tu perfil real.</p>
          </article>
          <article className="info-card landing-card">
            <p className="eyebrow">Empresas</p>
            <h2>Contrata con criterios claros</h2>
            <p>Vacantes por requisitos concretos y evaluación transparente, explicable y trazable.</p>
          </article>
        </div>
      </section>
    </div>
  )
}
