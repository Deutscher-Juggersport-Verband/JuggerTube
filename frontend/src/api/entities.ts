import { request } from './client'
import type { Entity, EntityKind, Page } from './types'

export const entitiesApi = {
  list: <T extends Entity>(kind: EntityKind, page: number) =>
    request<Page<T>>('GET', `/${kind}?page=${page}`),
  options: <T extends Entity>(kind: EntityKind) =>
    request<{ items: T[] }>('GET', `/${kind}/options`).then((r) => r.items),
  get: <T extends Entity>(kind: EntityKind, id: number) =>
    request<{ item: T }>('GET', `/${kind}/${id}`).then((r) => r.item),
  create: <T extends Entity>(kind: EntityKind, data: Record<string, unknown>) =>
    request<{ item: T }>('POST', `/${kind}`, data).then((r) => r.item),
  update: <T extends Entity>(kind: EntityKind, id: number, data: Record<string, unknown>) =>
    request<{ item: T }>('PUT', `/${kind}/${id}`, data).then((r) => r.item),
  remove: (kind: EntityKind, id: number) => request<null>('DELETE', `/${kind}/${id}`),
}
