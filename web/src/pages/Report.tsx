import { useEffect, useState } from 'react'
import { type IncidentReport, approveReport, fetchReport } from '../api'
import { useEventSource } from '../hooks/useEventSource'

interface ReportProps {
  reportId: string
  onBack: () => void
}

export function Report({ reportId, onBack }: ReportProps) {
  const [report, setReport] = useState<IncidentReport | null>(null)
  const [loading, setLoading] = useState(true)
  const [approving, setApproving] = useState(false)
  const [confirmOpen, setConfirmOpen] = useState(false)
  const [error, setError] = useState<string | null>(null)

  const stream = useEventSource(reportId ? `/api/reports/${encodeURIComponent(reportId)}/events` : null)

  useEffect(() => {
    let cancelled = false
    setLoading(true)
    setError(null)
    setConfirmOpen(false)
    fetchReport(reportId)
      .then((data) => {
        if (!cancelled) setReport(data)
      })
      .catch((err) => {
        if (!cancelled) {
          setError(err instanceof Error ? err.message : 'Failed to load report.')
        }
      })
      .finally(() => {
        if (!cancelled) setLoading(false)
      })
    return () => {
      cancelled = true
    }
  }, [reportId])

  async function handleConfirmApprove() {
    if (!report || report.status === 'approved') return
    setApproving(true)
    setError(null)
    try {
      const updated = await approveReport(report.id)
      setReport(updated)
      setConfirmOpen(false)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to approve report.')
    } finally {
      setApproving(false)
    }
  }

  const confidencePercent = report ? Math.round(Math.max(0, Math.min(1, report.confidence)) * 100) : 0
  const isApproved = report?.status === 'approved'
  const displayedSteps = stream.steps.length > 0 ? stream.steps : (report?.steps ?? [])

  return (
    <section className="panel" aria-labelledby="report-heading">
      <div className="report-topbar">
        <button type="button" className="btn-secondary" onClick={onBack}>
          New Investigation
        </button>
        {report && (
          <span
            className={`status-badge ${isApproved ? 'status-approved' : 'status-pending'}`}
            role="status"
          >
            {report.status}
          </span>
        )}
      </div>

      {loading && (
        <p className="muted" role="status">
          Loading incident report...
        </p>
      )}

      {error && (
        <p className="error-banner" role="alert">
          {error}
        </p>
      )}

      {!loading && report && (
        <div className="report-body">
          <header className="report-header">
            <p className="report-id">
              Report ID: <code>{report.id}</code>
              {report.ticket_id && (
                <>
                  {' '}
                  · Ticket: <code>{report.ticket_id}</code>
                </>
              )}
            </p>
            <h1 id="report-heading">{report.summary}</h1>
            <p className="alert-context">
              <strong>Alert:</strong> {report.alert}
            </p>
          </header>

          <div className="report-grid">
            <div className="card">
              <h2>Suspected Cause</h2>
              <p>{report.suspected_cause}</p>
            </div>

            <div className="card">
              <h2>Confidence</h2>
              <div className="confidence-row">
                <progress
                  className="confidence-bar"
                  max={100}
                  value={confidencePercent}
                  aria-label="Investigation confidence"
                >
                  {confidencePercent}%
                </progress>
                <span className="confidence-value">{confidencePercent}%</span>
              </div>
            </div>
          </div>

          <section className="card" aria-labelledby="evidence-heading">
            <h2 id="evidence-heading">Evidence</h2>
            {report.evidence.length === 0 ? (
              <p className="muted">No evidence items recorded.</p>
            ) : (
              <ul className="evidence-list">
                {report.evidence.map((item, index) => (
                  <li key={`${item.source}-${index}`} className="evidence-item">
                    <div className="evidence-meta">
                      <span className="source-tag">{item.source}</span>
                      <code className="evidence-query">{item.query}</code>
                    </div>
                    <p className="evidence-snippet">{item.snippet}</p>
                  </li>
                ))}
              </ul>
            )}
          </section>

          <section className="card" aria-labelledby="actions-heading">
            <h2 id="actions-heading">Proposed Actions</h2>
            {report.proposed_actions.length === 0 ? (
              <p className="muted">No actions proposed.</p>
            ) : (
              <ol className="actions-list">
                {report.proposed_actions.map((action, index) => (
                  <li key={index}>{action}</li>
                ))}
              </ol>
            )}
          </section>

          {displayedSteps.length > 0 && (
            <section className="card" aria-labelledby="steps-heading">
              <h2 id="steps-heading">Agent Steps</h2>
              <ol className="steps-list">
                {displayedSteps.map((step, index) => (
                  <li key={`${step.step}-${step.kind}-${index}`} className="step-item">
                    <span className="step-kind">{step.kind}</span>
                    <span>{step.summary}</span>
                  </li>
                ))}
              </ol>
            </section>
          )}

          <footer className="report-footer">
            <button
              type="button"
              className="btn-primary"
              onClick={() => setConfirmOpen(true)}
              disabled={approving || isApproved}
            >
              {isApproved ? 'Approved' : approving ? 'Approving...' : 'Approve'}
            </button>
            <p className="muted">
              {isApproved
                ? report.ticket_id
                  ? `Approved and ticket ${report.ticket_id} created.`
                  : 'This report has been approved.'
                : 'Review evidence and proposed actions before approving.'}
            </p>
          </footer>
        </div>
      )}

      {confirmOpen && report && (
        <div className="dialog-backdrop" role="presentation">
          <div
            className="dialog-card"
            role="dialog"
            aria-modal="true"
            aria-labelledby="approve-dialog-title"
          >
            <h2 id="approve-dialog-title">Confirm ticket creation</h2>
            <p>
              Approve this report and create a follow-up incident ticket for{' '}
              <strong>{report.alert}</strong>?
            </p>
            <div className="dialog-actions">
              <button
                type="button"
                className="btn-secondary"
                onClick={() => setConfirmOpen(false)}
                disabled={approving}
              >
                Cancel
              </button>
              <button
                type="button"
                className="btn-primary"
                onClick={handleConfirmApprove}
                disabled={approving}
              >
                {approving ? 'Approving...' : 'Confirm Approve'}
              </button>
            </div>
          </div>
        </div>
      )}
    </section>
  )
}
