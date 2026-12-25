import { fireEvent, render, screen, waitFor } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { App } from './App'
import type { IncidentReport } from './api'

const sampleReport: IncidentReport = {
  id: 'rep-123',
  alert: 'High 5xx rate on checkout',
  summary: 'Stub investigation for alert: High 5xx rate on checkout',
  evidence: [
    {
      source: 'prometheus',
      query: 'rate(http_requests_total{status=~"5.."}[5m])',
      snippet: 'Simulated 5xx error spike (0.18 req/s) over the last 5 minutes.',
    },
  ],
  suspected_cause: 'Simulated upstream dependency timeout (stub report).',
  proposed_actions: ['Check recent deployments for the affected service.'],
  confidence: 0.65,
  status: 'pending',
  steps: [{ step: 1, kind: 'final', summary: 'Produced incident report' }],
}

class MockEventSource {
  onmessage: ((event: MessageEvent<string>) => void) | null = null
  onerror: (() => void) | null = null
  constructor(_url: string) {
    void _url
  }
  close() {}
}

function jsonResponse(body: unknown, status = 200): Response {
  return new Response(JSON.stringify(body), {
    status,
    headers: { 'Content-Type': 'application/json' },
  })
}

describe('AI Ops Agent UI', () => {
  const fetchMock = vi.fn<typeof fetch>()

  beforeEach(() => {
    fetchMock.mockReset()
    vi.stubGlobal('fetch', fetchMock)
    vi.stubGlobal('EventSource', MockEventSource)
  })

  afterEach(() => {
    vi.unstubAllGlobals()
  })

  it('submits an alert, renders the report, confirms approve dialog, and shows ticket id', async () => {
    fetchMock
      .mockResolvedValueOnce(jsonResponse({ id: sampleReport.id }))
      .mockResolvedValueOnce(jsonResponse(sampleReport))
      .mockResolvedValueOnce(
        jsonResponse({ ...sampleReport, status: 'approved', ticket_id: 'INC-1234ABCD' }),
      )

    render(<App />)

    const input = screen.getByLabelText(/alert message/i)
    fireEvent.change(input, { target: { value: sampleReport.alert } })
    fireEvent.click(screen.getByRole('button', { name: /start investigation/i }))

    await waitFor(() => {
      expect(screen.getByRole('heading', { name: sampleReport.summary })).toBeInTheDocument()
    })

    expect(screen.getByText('rate(http_requests_total{status=~"5.."}[5m])')).toBeInTheDocument()
    expect(screen.getByText(sampleReport.suspected_cause)).toBeInTheDocument()
    expect(screen.getByRole('progressbar', { name: /investigation confidence/i })).toHaveAttribute(
      'value',
      '65',
    )
    expect(screen.getByText('65%', { selector: '.confidence-value' })).toBeInTheDocument()
    expect(screen.getByText('Produced incident report')).toBeInTheDocument()
    expect(screen.getByRole('status')).toHaveTextContent('pending')

    // Open confirm dialog, cancel once (no POST /approve sent).
    fireEvent.click(screen.getByRole('button', { name: /^approve$/i }))
    expect(screen.getByRole('dialog')).toBeInTheDocument()
    fireEvent.click(screen.getByRole('button', { name: /cancel/i }))
    expect(screen.queryByRole('dialog')).not.toBeInTheDocument()
    expect(fetchMock).toHaveBeenCalledTimes(2)

    // Re-open confirm dialog and confirm approval.
    fireEvent.click(screen.getByRole('button', { name: /^approve$/i }))
    fireEvent.click(screen.getByRole('button', { name: /confirm approve/i }))

    await waitFor(() => {
      expect(screen.getByRole('status')).toHaveTextContent('approved')
    })
    expect(screen.getByRole('button', { name: /approved/i })).toBeDisabled()
    expect(screen.getByText('Approved and ticket INC-1234ABCD created.')).toBeInTheDocument()

    expect(fetchMock).toHaveBeenNthCalledWith(3, '/api/reports/rep-123/approve', { method: 'POST' })
  })

  it('opens History view and loads a past report', async () => {
    fetchMock
      .mockResolvedValueOnce(jsonResponse([sampleReport]))
      .mockResolvedValueOnce(jsonResponse(sampleReport))

    render(<App />)

    fireEvent.click(screen.getByRole('button', { name: /^history$/i }))
    await waitFor(() => {
      expect(screen.getByText(sampleReport.alert)).toBeInTheDocument()
    })

    fireEvent.click(screen.getByRole('button', { name: new RegExp(sampleReport.alert, 'i') }))
    await waitFor(() => {
      expect(screen.getByRole('heading', { name: sampleReport.summary })).toBeInTheDocument()
    })
  })

  it('validates empty alert input without calling the API', async () => {
    render(<App />)

    fireEvent.click(screen.getByRole('button', { name: /start investigation/i }))

    expect(await screen.findByRole('alert')).toHaveTextContent(/enter an alert message/i)
    expect(fetchMock).not.toHaveBeenCalled()
  })

  it('shows an error when the investigate request fails', async () => {
    fetchMock.mockResolvedValueOnce(jsonResponse({ detail: 'Backend unavailable' }, 503))

    render(<App />)

    fireEvent.change(screen.getByLabelText(/alert message/i), {
      target: { value: 'Disk usage at 98% on node-1' },
    })
    fireEvent.click(screen.getByRole('button', { name: /start investigation/i }))

    expect(await screen.findByRole('alert')).toHaveTextContent('Backend unavailable')
  })
})
