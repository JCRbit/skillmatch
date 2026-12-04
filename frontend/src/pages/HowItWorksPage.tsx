export function HowItWorksPage() {
  return (
    <div className="landing">
      <section className="page-header">
        <p className="eyebrow">Cómo funciona</p>
        <h1>Matching explicable, paso a paso</h1>
        <p className="lead">
          SkillMatch conecta competencias demostradas con vacantes reales. Sin decisiones automáticas: el sistema explica, las personas deciden.
        </p>
      </section>

      <section className="landing-section">
        <div className="steps-grid">
          <article className="step-card">
            <span className="step-card__num">1</span>
            <h3>Perfil con evidencia</h3>
            <p>El talento registra skills y proyectos. Cada competencia puede respaldarse con evidencia verificable.</p>
          </article>
          <article className="step-card">
            <span className="step-card__num">2</span>
            <h3>Vacantes por requisitos</h3>
            <p>Las empresas definen requisitos esenciales, deseables y condiciones objetivas.</p>
          </article>
          <article className="step-card">
            <span className="step-card__num">3</span>
            <h3>Encaje transparente</h3>
            <p>El sistema muestra el encaje por requisito con explicaciones claras. La decisión final siempre es humana.</p>
          </article>
        </div>
      </section>

      <section className="landing-section">
        <div className="section-heading">
          <p className="eyebrow">Principios</p>
          <h2>Diseñado para confianza</h2>
        </div>
        <div className="role-grid">
          <article className="info-card landing-card">
            <h3>Sin decisiones automáticas</h3>
            <p>El indicador de compatibilidad orienta; no decide. La revisión humana es obligatoria.</p>
          </article>
          <article className="info-card landing-card">
            <h3>Privacidad por defecto</h3>
            <p>El contacto solo se comparte tras interés mutuo y consentimiento explícito.</p>
          </article>
          <article className="info-card landing-card">
            <h3>Evidencia verificable</h3>
            <p>Las competencias se respaldan con proyectos y evidencias, no solo con palabras clave.</p>
          </article>
        </div>
      </section>
    </div>
  )
}
