import { useCallback, useEffect, useRef, useState } from 'react'
import type { HistoryResult } from './scan'

type Domain = { hostname: string, count: number }
type Failure = { message: string, retry: boolean }
type Lookup = {
  saved: HistoryResult | null
  pending: string | null
  error: Failure | null
}

async function readDomains(signal: AbortSignal): Promise<Domain[]> {
  const response = await fetch('/api/domains', { signal, cache: 'no-store' })
  if (!response.ok) throw new Error()
  const list = await response.json()
  if (!Array.isArray(list) || !list.every(item =>
    typeof item?.hostname === 'string' && Number.isInteger(item.count)
  )) throw new Error()
  return list
}

export function useHistory() {
  const [domains, setDomains] = useState<Domain[]>([])
  const [listFailed, setListFailed] = useState(false)
  const [host, setHost] = useState('')
  const [state, setState] = useState<Lookup>({
    saved: null, pending: '', error: null,
  })
  const current = useRef<AbortController | null>(null)

  const lookup = useCallback(async (input?: string) => {
    current.current?.abort()
    const request = new AbortController()
    current.current = request
    const signal = AbortSignal.any([request.signal, AbortSignal.timeout(10000)])
    let name = input?.trim() ?? ''
    setState(previous => ({ ...previous, pending: name, error: null }))

    if (input === undefined) {
      try {
        const list = await readDomains(signal)
        if (request.signal.aborted) return
        setDomains(list)
        setListFailed(false)
        name = list[0]?.hostname ?? ''
        if (!name) {
          setState({ saved: null, pending: null, error: null })
          return
        }
      } catch {
        if (request.signal.aborted) return
        setListFailed(true)
        setState(previous => ({ ...previous, pending: null }))
        return
      }
    }

    // The history endpoint matches exact saved spelling.
    const match = domains.find(item => item.hostname === name) ??
      domains.find(item => item.hostname.toLowerCase() === name.toLowerCase())
    name = match?.hostname ?? name
    setHost(name)
    // A failed switch must never show the previous domain under the new name.
    setState(previous => ({
      saved: previous.saved?.hostname === name ? previous.saved : null,
      pending: name,
      error: null,
    }))
    const fail = (message: string, retry = true) => {
      if (!request.signal.aborted) {
        setState(previous => ({ ...previous, pending: null, error: { message, retry } }))
      }
    }

    if (!name) {
      fail('Enter a hostname such as portal.example.', false)
      return
    }

    try {
      const query = new URLSearchParams({ hostname: name })
      const response = await fetch('/api/history?' + query, { signal, cache: 'no-store' })
      if (response.status === 422) {
        fail('Use a hostname such as portal.example without a protocol, path or port.', false)
        return
      }
      if (!response.ok) throw new Error()
      const data: HistoryResult = await response.json()
      if (request.signal.aborted) return
      if (data.hostname !== name || !Array.isArray(data.scans)) throw new Error()
      setState({ saved: data, pending: null, error: null })

      // Refresh counts after a manual lookup without blocking the results.
      if (input !== undefined) {
        try {
          const list = await readDomains(signal)
          if (!request.signal.aborted) {
            setDomains(list)
            setListFailed(false)
          }
        } catch {
          if (!request.signal.aborted) setListFailed(true)
        }
      }
    } catch {
      fail(signal.aborted ? 'The lookup timed out.' : 'Could not load history. Check the FastAPI terminal.')
    }
  }, [domains])

  // Keep the startup request independent of changes to the domain list.
  const initialLookup = useRef(lookup)
  useEffect(() => {
    void initialLookup.current()
    return () => current.current?.abort()
  }, [])

  function editHost(value: string) {
    setHost(value)
    if (state.error) setState(previous => ({ ...previous, error: null }))
  }

  return { ...state, domains, listFailed, host, editHost, lookup }
}
