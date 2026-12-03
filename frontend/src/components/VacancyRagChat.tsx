import { useState, type FormEvent } from 'react'
import { askAboutVacancy, type RagAnswer } from '../api/rag'

interface VacancyRagChatProps {
  vacancyId: number
  accessToken?: string | null
  ask?: (vacancyId: number, question: string, accessToken: string) => Promise<RagAnswer>
}

interface ChatMessage {
  question: string
  result: RagAnswer
}

export function VacancyRagChat({
  vacancyId,
  accessToken,
  ask = askAboutVacancy,
}: VacancyRagChatProps) {
  const [question, setQuestion] = useState('')
  const [messages, setMessages] = useState<ChatMessage[]>([])
  const [isSending, setIsSending] = useState(false)
  const [error, setError] = useState<string | null>(null)

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const trimmedQuestion = question.trim()
    if (!trimmedQuestion || !accessToken || isSending) return

    setIsSending(true)
    setError(null)
    try {
      const result = await ask(vacancyId, trimmedQuestion, accessToken)
      setMessages((current) => [...current, { question: trimmedQuestion, result }])
      setQuestion('')
    } catch (err) {
      setError(err instanceof Error ? err.message : 'No se pudo consultar la vacante.')
    } finally {
      setIsSending(false)
    }
  }

  return (
    <section className="vacancy-chat" aria-label="Chat sobre la vacante">
      <p className="muted">
        Pregunta sobre esta oferta. Las respuestas se basan en su descripción y requisitos publicados.
      </p>
      <form className="vacancy-chat__form" onSubmit={(event) => void handleSubmit(event)}>
        <label className="field" htmlFor={`vacancy-question-${vacancyId}`}>
          <span>Tu pregunta</span>
          <textarea
            id={`vacancy-question-${vacancyId}`}
            value={question}
            onChange={(event) => setQuestion(event.target.value)}
            maxLength={2000}
            required
            rows={2}
            placeholder="¿Qué competencias son esenciales?"
          />
        </label>
        <button
          className="btn btn--secondary"
          type="submit"
          disabled={!accessToken || !question.trim() || isSending}
        >
          {isSending ? 'Consultando…' : 'Preguntar'}
        </button>
      </form>
      {!accessToken && <p role="alert">Inicia sesión para consultar esta vacante.</p>}
      {error && <p role="alert">{error}</p>}
      {isSending && <p role="status">Buscando información autorizada…</p>}
      <ol className="vacancy-chat__messages" aria-live="polite">
        {messages.map((message, index) => (
          <li key={`${index}-${message.question}`} className="vacancy-chat__message">
            <p><strong>Tu pregunta:</strong> {message.question}</p>
            <p><strong>Respuesta:</strong> {message.result.answer}</p>
            {message.result.citations.length > 0 && (
              <div>
                <strong>Fuentes</strong>
                <ul>
                  {message.result.citations.map((citation) => (
                    <li key={`${citation.source_id}-${citation.chunk_id}`}>
                      <span>{citation.source_title}</span>
                    </li>
                  ))}
                </ul>
              </div>
            )}
          </li>
        ))}
      </ol>
    </section>
  )
}
