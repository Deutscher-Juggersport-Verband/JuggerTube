/** Fehler aus der API: {"errors": [{code, message, field?, ...}]} */
export interface ApiErrorItem {
  code: string
  message: string
  field?: string
  [extra: string]: unknown
}

export class ApiError extends Error {
  status: number
  errors: ApiErrorItem[]

  constructor(status: number, errors: ApiErrorItem[]) {
    super(errors[0]?.message ?? `HTTP ${status}`)
    this.status = status
    this.errors = errors
  }

  /** Fehler ohne Bezug zu einem Formularfeld (z. B. invalid_credentials, invalid_token) */
  get general(): ApiErrorItem[] {
    return this.errors.filter((e) => !e.field || NON_FORM_FIELDS.includes(e.field))
  }

  /** Feldfehler: Feld -> erster Fehler */
  get fields(): Record<string, ApiErrorItem> {
    const result: Record<string, ApiErrorItem> = {}
    for (const error of this.errors) {
      if (error.field && !result[error.field]) result[error.field] = error
    }
    return result
  }
}

/** Felder, die kein Eingabefeld im Formular haben */
const NON_FORM_FIELDS = ['token', '__all__']

type Method = 'GET' | 'POST' | 'PATCH' | 'PUT' | 'DELETE'

export async function request<T>(method: Method, path: string, body?: unknown): Promise<T> {
  const init: RequestInit = { method, credentials: 'same-origin', headers: {} }
  if (body instanceof FormData) {
    init.body = body
  } else if (body !== undefined) {
    init.body = JSON.stringify(body)
    init.headers = { 'Content-Type': 'application/json' }
  }

  let response: Response
  try {
    response = await fetch(`/api${path}`, init)
  } catch {
    throw new ApiError(0, [{ code: 'network_error', message: 'Network error' }])
  }

  const data = response.status === 204 ? null : await response.json().catch(() => null)
  if (!response.ok) {
    const errors: ApiErrorItem[] = data?.errors ?? [
      { code: 'server_error', message: `HTTP ${response.status}` },
    ]
    throw new ApiError(response.status, errors)
  }
  return data as T
}
