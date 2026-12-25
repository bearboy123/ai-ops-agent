import { type FormEvent, useState } from 'react'
import { investigateAlert } from '../api'

const EXAMPLE_ALERTS = [
  'High 5xx error rate on checkout-service (>5% for 5m)',
  'p95 latency spike on orders-api after deploy v2.4.1',
  'CrashLoopBackOff in payments-worker namespace prod',
]

interface InvestigateProps {
  onReportCreated: (reportId: string) => void
}

export function Investigate({ onReportCreated }: InvestigateProps) {
  const [alert, setAlert] = useState('')
  const [submitting, setSubmitting] = useState(false)
  const [error, setError] = useState<string | null>(null)

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const trimmed = alert.trim()
    if (!trimmed) {
      setError('Enter an alert message before starting an investigation.')
      return
    }
    setError(null)
    setSubmitting(true)
    try {
      const result = await investigateAlert(trimmed)
      onReportCreated(result.id)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to submit alert.')
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <section className="panel" aria-labelledby="investigate-heading">
      <div className="panel-header">
        <h1 id="investigate-heading">Investigate an Alert</h1>
        <p className="subtitle">
          Submit an alert payload to collect evidence and generate a draft incident report.
          Read-only by default; human approval is required before any ticket is created.
        </p>
      </div>

      <form className="investigate-form" onSubmit={handleSubmit} noValidate>
        <label htmlFor="alert-input" className="field-label">
          Alert message
        </label>
        <textarea
          id="alert-input"
          className="alert-textarea"
          rows={4}
          maxLength={2000}
          placeholder="Describe the firing alert, affected service, and time window..."
          value={alert}
          onChange={(e) => {
            setAlert(e.target.value)
            if (error) setError(null)
          }}
          disabled={submitting}
          required
        />

        <div className="example-row" aria-label="Example alerts">
          <span className="example-label">Examples:</span>
          {EXAMPLE_ALERTS.map((example) => (
            <button
              key={example}
              type="button"
              className="chip"
              onClick={() => {
                setAlert(example)
                setError(null)
              }}
              disabled={submitting}
            >
              {example}
            </button>
          ))}
        </div>

        {error && (
          <p className="error-banner" role="alert">
            {error}
          </p>
        )}

        <div className="form-actions">
          <button type="submit" className="btn-primary" disabled={submitting}>
            {submitting ? 'Investigating...' : 'Start Investigation'}
          </button>
        </div>
      </form>
    </section>
  )
}
