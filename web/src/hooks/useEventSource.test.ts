import { renderHook, act } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { useEventSource } from './useEventSource'

class MockEventSource {
  static instances: MockEventSource[] = []
  url: string
  closed = false
  onmessage: ((event: MessageEvent<string>) => void) | null = null
  onerror: (() => void) | null = null

  constructor(url: string) {
    this.url = url
    MockEventSource.instances.push(this)
  }

  emit(payload: unknown) {
    this.onmessage?.({ data: JSON.stringify(payload) } as MessageEvent<string>)
  }

  close() {
    this.closed = true
  }
}

describe('useEventSource', () => {
  beforeEach(() => {
    MockEventSource.instances = []
    vi.stubGlobal('EventSource', MockEventSource)
  })

  afterEach(() => {
    vi.unstubAllGlobals()
  })

  it('collects step events and closes on done', () => {
    const { result } = renderHook(() => useEventSource('/api/reports/r1/events'))
    expect(MockEventSource.instances).toHaveLength(1)
    const es = MockEventSource.instances[0]

    act(() => {
      es.emit({ type: 'step', step: { step: 1, kind: 'tool', summary: 'Executed prom_query' } })
      es.emit({ type: 'done', status: 'completed' })
    })

    expect(result.current.steps).toEqual([
      { step: 1, kind: 'tool', summary: 'Executed prom_query' },
    ])
    expect(result.current.done).toBe(true)
    expect(es.closed).toBe(true)
  })

  it('closes the EventSource on unmount', () => {
    const { unmount } = renderHook(() => useEventSource('/api/reports/r2/events'))
    const es = MockEventSource.instances[0]
    expect(es.closed).toBe(false)

    unmount()
    expect(es.closed).toBe(true)
  })
})
