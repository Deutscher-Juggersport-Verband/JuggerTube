import { useState } from 'react'
import type { FormEvent } from 'react'
import { ApiError } from '../api/client'

/** Formular-Absenden mit busy-Zustand und API-Fehlern */
export function useSubmit(action: () => Promise<void>) {
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState<ApiError | null>(null)

  const onSubmit = async (event?: FormEvent) => {
    event?.preventDefault()
    setBusy(true)
    setError(null)
    try {
      await action()
    } catch (caught) {
      if (caught instanceof ApiError) setError(caught)
      else throw caught
    } finally {
      setBusy(false)
    }
  }

  return { busy, error, setError, onSubmit, fieldErrors: error?.fields ?? {} }
}
