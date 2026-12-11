import { request } from './client'

export interface ApiKey {
  id: number
  name: string
  auto_approve: boolean
  created_at: string
  last_used_at: string | null
  revoked_at: string | null
}

export const apiKeysApi = {
  own: () => request<{ items: ApiKey[] }>('GET', '/account/api-keys').then((r) => r.items),
  create: (name: string) => request<{ item: ApiKey; key: string }>('POST', '/account/api-keys', { name }),
  revoke: (id: number) => request<{ item: ApiKey }>('DELETE', `/account/api-keys/${id}`).then((r) => r.item),
  ofUser: (userId: number) =>
    request<{ items: ApiKey[] }>('GET', `/admin/users/${userId}/api-keys`).then((r) => r.items),
  setAutoApprove: (id: number, autoApprove: boolean) =>
    request<{ item: ApiKey }>('PATCH', `/admin/api-keys/${id}`, { auto_approve: autoApprove }).then((r) => r.item),
}

/** Swagger-Seite (architektur.md) */
export const API_DOCS_URL = '/api/docs/swagger/'
