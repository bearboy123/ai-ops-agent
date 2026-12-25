import { useEffect, useState } from 'react'
import { type IncidentReport, listReports } from '../api'

interface HistoryProps {
  onSelectReport: (reportId: string) => void
  onNewInvestigation: () => void
}

export function History({ onSelectReport, onNewInvestigation }: HistoryProps) {
  const [reports, setReports] = useState<IncidentReport[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    let cancelled = false
    setLoading(true)
    setError(null)
    listReports()
      .then((items) => {
        if (!cancelled) setReports(items)
      })
      .catch((err) => {
        if (!cancelled) {
          setError(err instanceof Error ? err.message : 'Failed to load report history.')
        }
      })
      .finally(() => {
        if (!cancelled) setLoading(false)
      })
    return () => {
      cancelled = true
    }
  }, [])

  return (
    <section className="panel" aria-labelledby="history-heading">
      <div className="report-topbar">
        <div>
          <h1 id="history-heading" className="history-title">Investigation History</h1>
          <p className="subtitle">Recent incident reports stored in this session.</p>
        </div>
        <button type="button" className="btn-primary" onClick={onNewInvestigation}>
          New Investigation
        </button>
      </div>

      {loading && (
        <p className="muted" role="status">
          Loading history...
        </p>
      )}

      {error && (
        <p className="error-banner" role="alert">
          {error}
        </p>
      )}

      {!loading && !error && reports.length === 0 && (
        <p className="muted">No investigations yet. Submit an alert to create the first report.</p>
      )}

      {!loading && !error && reports.length > 0 && (
        <ul className="history-list">
          {reports.map((report) => {
            const pct = Math.round(Math.max(0, Math.min(1, report.confidence)) * 100)
            const isApproved = report.status === 'approved'
            return (
              <li key={report.id} className="history-item">
                <button
                  type="button"
                  className="history-row"
                  onClick={() => onSelectReport(report.id)}
                >
                  <div className="history-main">
                    <span className="history-alert">{report.alert}</span>
                    <span className="history-cause">{report.suspected_cause}</span>
                  </div>
                  <div className="history-meta">
                    <span className="confidence-value">{pct}%</span>
                    <span
                      className={`status-badge ${isApproved ? 'status-approved' : 'status-pending'}`}
                    >
                      {report.status}
                    </span>
                  </div>
                </button>
              </li>
            )
          })}
        </ul>
      )}
    </section>
  )
}
