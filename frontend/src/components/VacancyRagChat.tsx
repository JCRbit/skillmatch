import { useState, type FormEvent } from 'react'
import { useTranslation } from 'react-i18next'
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
  const { t } = useTranslation('matching')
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
      setError(err instanceof Error ? err.message : t('vacancyChat.errorFallback'))
    } finally {
      setIsSending(false)
    }
  }

  return (
    <section className="vacancy-chat" aria-label={t('vacancyChat.aria')}>
      <p className="muted">{t('vacancyChat.intro')}</p>
      <form className="vacancy-chat__form" onSubmit={(event) => void handleSubmit(event)}>
        <label className="field" htmlFor={`vacancy-question-${vacancyId}`}>
          <span>{t('vacancyChat.questionLabel')}</span>
          <textarea
            id={`vacancy-question-${vacancyId}`}
            value={question}
            onChange={(event) => setQuestion(event.target.value)}
            maxLength={2000}
            required
            rows={2}
            placeholder={t('vacancyChat.placeholder')}
          />
        </label>
        <button
          className="btn btn--secondary"
          type="submit"
          disabled={!accessToken || !question.trim() || isSending}
        >
          {isSending ? t('vacancyChat.sending') : t('vacancyChat.ask')}
        </button>
      </form>
      {!accessToken && <p role="alert">{t('vacancyChat.loginRequired')}</p>}
      {error && <p role="alert">{error}</p>}
      {isSending && <p role="status">{t('vacancyChat.loading')}</p>}
      <ol className="vacancy-chat__messages" aria-live="polite">
        {messages.map((message, index) => (
          <li key={`${index}-${message.question}`} className="vacancy-chat__message">
            <p><strong>{t('vacancyChat.yourQuestion')}</strong> {message.question}</p>
            <p><strong>{t('vacancyChat.answer')}</strong> {message.result.answer}</p>
            {message.result.citations.length > 0 && (
              <div>
                <strong>{t('vacancyChat.sources')}</strong>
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
