import { useEffect, useState } from 'react'
import type { AgentStep } from '../api'

interface StreamMessage {
  type?: string
  step?: AgentStep
}

export interface EventSourceState {
  steps: AgentStep[]
  done: boolean
  error: string | null
}

/**
 * Subscribes to an SSE endpoint emitting `{ type: "step", step }` and `{ type: "done" }`.
 * Automatically closes the EventSource on `done` or unmount.
 */
export function useEventSource(url: string | null): EventSourceState {
  const [steps, setSteps] = useState<AgentStep[]>([])
  const [done, setDone] = useState(false)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    setSteps([])
    setDone(false)
    setError(null)

    if (!url || typeof EventSource === 'undefined') {
      return
    }

    const source = new EventSource(url)

    source.onmessage = (event: MessageEvent<string>) => {
      try {
        const parsed = JSON.parse(event.data) as StreamMessage
        if (parsed.type === 'step' && parsed.step) {
          const step = parsed.step
          setSteps((prev) => [...prev, step])
        } else if (parsed.type === 'done') {
          setDone(true)
          source.close()
        }
      } catch {
        setError('Received malformed progress event.')
      }
    }

    source.onerror = () => {
      setError('Live progress stream disconnected.')
      source.close()
    }

    return () => {
      source.close()
    }
  }, [url])

  return { steps, done, error }
}
