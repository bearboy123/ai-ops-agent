export interface EvidenceItem {
  source: string
  query: string
  snippet: string
}

export interface AgentStep {
  step: number
  kind: 'llm' | 'tool' | 'repair' | 'final' | 'step_limit'
  summary: string
  tool_name?: string | null
  prompt_tokens?: number
  completion_tokens?: number
}

export interface IncidentReport {
  id: string
  alert: string
  summary: string
  evidence: EvidenceItem[]
  suspected_cause: string
  proposed_actions: string[]
  confidence: number
  status: string
  run_status?: string
  steps?: AgentStep[]
  steps_used?: number
  total_tokens?: number
  ticket_id?: string | null
  created_at?: string
}

export interface InvestigateResponse {
  id: string
}

async function parseError(response: Response): Promise<string> {
  try {
    const body = (await response.json()) as { detail?: unknown }
    if (typeof body.detail === 'string' && body.detail.trim()) {
      return body.detail
    }
  } catch {
    // Fall back to status text when the body is not JSON.
  }
  return `Request failed (${response.status} ${response.statusText})`.trim()
}

export async function investigateAlert(alert: string): Promise<InvestigateResponse> {
  const response = await fetch('/api/investigate', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ alert }),
  })
  if (!response.ok) {
    throw new Error(await parseError(response))
  }
  return (await response.json()) as InvestigateResponse
}

export async function listReports(): Promise<IncidentReport[]> {
  const response = await fetch('/api/reports')
  if (!response.ok) {
    throw new Error(await parseError(response))
  }
  return (await response.json()) as IncidentReport[]
}

export async function fetchReport(reportId: string): Promise<IncidentReport> {
  const response = await fetch(`/api/reports/${encodeURIComponent(reportId)}`)
  if (!response.ok) {
    throw new Error(await parseError(response))
  }
  return (await response.json()) as IncidentReport
}

export async function approveReport(reportId: string): Promise<IncidentReport> {
  const response = await fetch(`/api/reports/${encodeURIComponent(reportId)}/approve`, {
    method: 'POST',
  })
  if (!response.ok) {
    throw new Error(await parseError(response))
  }
  return (await response.json()) as IncidentReport
}
