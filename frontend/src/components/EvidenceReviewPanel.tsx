
import { useEffect, useRef, useState } from 'react'
import { isUnauthorized } from '../api/http'
import { listEvidences, reviewEvidence } from '../api/projects'
import type { Evidence, EvidenceReviewPayload, Project } from '../types/projects'
import { replaceEvidence } from '../utils/evidence'
import { EvidenceReviewList } from './EvidenceReviewList'

interface EvidenceReviewPanelProps {
  project: Project
  accessToken: string
  /** Se invoca si el servidor responde 401 (sesión caducada). Debe ser estable entre renders. */
  onUnauthorized: () => void
}

type LoadState =
  | { status: 'loading' }
  | { status: 'error'; message: string }
  | { status: 'ready'; evidences: Evidence[] }

const ACTION_NOTICES: Record<EvidenceReviewPayload['action'], string> = {
  confirm: 'Señal confirmada.',
  correct: 'Corrección guardada.',
  withdraw: 'Señal retirada. Puedes restaurarla desde «Retiradas».',
}

function messageOf(error: unknown): string {
  return error instanceof Error ? error.message : 'Ha ocurrido un error inesperado.'
}

/**
 * Revisión de las señales detectadas en un proyecto. Renderízalo con `key={project.id}` para que
 * cada proyecto empiece con su propio estado de carga.
 */
export function EvidenceReviewPanel({
  project,
  accessToken,
  onUnauthorized,
}: EvidenceReviewPanelProps) {
  const [state, setState] = useState<LoadState>({ status: 'loading' })
  const [reloadKey, setReloadKey] = useState(0)

  // El ref permite comprobar y actualizar los bloqueos sin esperar al siguiente render.
  const pendingIdsRef = useRef<Set<number>>(new Set())

  // El estado provoca el renderizado de las evidencias bloqueadas.
  const [pendingIds, setPendingIds] = useState<ReadonlySet<number>>(
    () => new Set(),
  )

  const [actionError, setActionError] = useState<string | null>(null)
  const [notice, setNotice] = useState<string | null>(null)

  useEffect(() => {
    let cancelled = false

    listEvidences(accessToken, project.id)
      .then((evidences) => {
        if (!cancelled) {
          setState({ status: 'ready', evidences })
        }
      })
      .catch((error: unknown) => {
        if (cancelled) return

        if (isUnauthorized(error)) {
          onUnauthorized()
        } else {
          setState({ status: 'error', message: messageOf(error) })
        }
      })

    return () => {
      cancelled = true
    }
  }, [accessToken, project.id, reloadKey, onUnauthorized])

  function reload() {
    setState({ status: 'loading' })
    setReloadKey((key) => key + 1)
  }

  async function handleReview(
    evidence: Evidence,
    payload: EvidenceReviewPayload,
  ): Promise<boolean> {
    const evidenceId = evidence.id

    // Evitar dos peticiones simultáneas sobre la misma evidencia.
    if (pendingIdsRef.current.has(evidenceId)) {
      return false
    }

    // Registrar inmediatamente la petición pendiente.
    const nextPendingIds = new Set(pendingIdsRef.current)
    nextPendingIds.add(evidenceId)

    pendingIdsRef.current = nextPendingIds
    setPendingIds(nextPendingIds)

    setActionError(null)
    setNotice(null)

    try {
      const updated = await reviewEvidence(
        accessToken,
        project.id,
        evidenceId,
        payload,
      )

      setState((current) =>
        current.status === 'ready'
          ? {
              status: 'ready',
              evidences: replaceEvidence(current.evidences, updated),
            }
          : current,
      )

      setNotice(ACTION_NOTICES[payload.action])
      return true
    } catch (error) {
      if (isUnauthorized(error)) {
        onUnauthorized()
      } else {
        setActionError(messageOf(error))
      }

      return false
    } finally {
      // Retirar únicamente esta evidencia del conjunto de peticiones pendientes.
      const remainingPendingIds = new Set(pendingIdsRef.current)
      remainingPendingIds.delete(evidenceId)

      pendingIdsRef.current = remainingPendingIds
      setPendingIds(remainingPendingIds)
    }
  }

  return (
    <section
      className="evidence-panel"
      aria-labelledby={`evidence-title-${project.id}`}
    >
      <h2 id={`evidence-title-${project.id}`}>
        Evidencias de «{project.name}»
      </h2>

      <p className="muted">
        Son propuestas automáticas por coincidencia de texto con la taxonomía
        de SkillMatch; no miden tu nivel. Tú decides: confirma las correctas,
        corrige las que no lo son y retira las que no quieras aportar.
      </p>

      {state.status === 'loading' && (
        <p role="status">Cargando evidencias…</p>
      )}

      {state.status === 'error' && (
        <div>
          <p className="form-error" role="alert">
            {state.message}
          </p>

          <button
            type="button"
            className="btn btn--secondary"
            onClick={reload}
          >
            Reintentar
          </button>
        </div>
      )}

      {state.status === 'ready' && (
        <EvidenceReviewList
          evidences={state.evidences}
          pendingIds={pendingIds}
          onReview={handleReview}
          accessToken={accessToken}
          projectId={project.id}
          onUnauthorized={onUnauthorized}
        />
      )}

      {actionError && (
        <p className="form-error" role="alert">
          {actionError}
        </p>
      )}

      <p className="form-success" role="status">
        {notice}
      </p>
    </section>
  )
}
