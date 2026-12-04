import { Link } from 'react-router-dom'
import { useAuth } from '../context/useAuth'

export function HomePage() {
  const { isAuthenticated, session } = useAuth()

  return (
    <div className="landing">
      <section className="landing-hero">
        <div className="landing-hero__content">
          <p className="eyebrow">Matching auditable por competencias verificables</p>
          <h1>Conecta talento junior con oportunidades reales</h1>
          <p className="lead">
            SkillMatch vincula habilidades demostradas con vacantes reales mediante
            explicaciones claras, privacidad por defecto y supervisión humana.
          </p>

          <div className="hero-actions">
            {isAuthenticated && session ? (
              <Link
                to={session.role === 'empresa' ? '/empresa' : '/talento'}
                className="btn btn--primary"
              >
                Ir a mi panel ({session.role})
              </Link>
            ) : (
              <>
                <Link to="/register?role=talento" className="btn btn--primary">
                  Soy talento
                </Link>
                <Link to="/register?role=empresa" className="btn btn--secondary">
                  Soy empresa
                </Link>
                <Link to="/login" className="btn btn--ghost" style={{ color: '#bfdbfe' }}>
                  Ya tengo cuenta
                </Link>
              </>
            )}
          </div>

          <div className="landing-trust">
            <span>✓ Sin decisiones automáticas</span>
            <span>✓ Evidencia verificable</span>
            <span>✓ Privacidad por defecto</span>
          </div>
        </div>

        <div className="landing-hero__visual" aria-hidden="true">
          <img src="/hero-illustration.png" alt="" className="landing-hero__image landing-hero__image--logo" />
          <div className="landing-hero__overlay" />
        </div>
      </section>

      <section className="landing-section">
        <div className="section-heading">
          <p className="eyebrow">Para quién es</p>
          <h2>Un puente claro entre talento y empresa</h2>
        </div>
        <div className="role-grid">
          <article className="info-card landing-card">
            <div className="landing-card__icon">🎓</div>
            <h2>Para Talento</h2>
            <p>
              Muestra tus competencias con evidencias verificables y descubre vacantes
              alineadas con tu perfil real, no solo con tu CV.
            </p>
          </article>
          <article className="info-card landing-card">
            <div className="landing-card__icon">🏢</div>
            <h2>Para Empresas</h2>
            <p>
              Publica vacantes por competencias concretas y evalúa candidaturas con
              criterios transparentes, explicables y trazables.
            </p>
          </article>
        </div>
      </section>

      <section className="landing-section landing-section--alt">
        <div className="section-heading">
          <p className="eyebrow">Cómo funciona</p>
          <h2>Matching explicable, paso a paso</h2>
        </div>
        <div className="steps-grid">
          <article className="step-card">
            <span className="step-card__num">1</span>
            <h3>Perfil con evidencia</h3>
            <p>El talento registra skills y proyectos. Cada competencia puede respaldarse con evidencia.</p>
          </article>
          <article className="step-card">
            <span className="step-card__num">2</span>
            <h3>Vacantes por requisitos</h3>
            <p>Las empresas definen requisitos esenciales, deseables y condiciones objetivas.</p>
          </article>
          <article className="step-card">
            <span className="step-card__num">3</span>
            <h3>Encaje transparente</h3>
            <p>El sistema explica el encaje por requisito. La decisión final siempre es humana.</p>
          </article>
        </div>
      </section>
    </div>
  )
}
