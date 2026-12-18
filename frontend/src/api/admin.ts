import type { Role } from './auth'
import { request } from './client'
import type { Channel, Page, Team, Tournament, Video } from './types'

export interface AdminUser {
  id: number
  username: string
  email: string
  name: string | null
  role: Role
  verified: boolean
  created_at: string
  is_deleted: boolean
  api_key_count: number
}

export type DeletedKind = 'tournaments' | 'teams' | 'channels' | 'videos' | 'users'
export const DELETED_KINDS: DeletedKind[] = ['videos', 'tournaments', 'teams', 'channels', 'users']

export interface DeletedItems {
  tournaments: Tournament
  teams: Team
  channels: Channel
  videos: Video
  users: AdminUser
}

export const adminApi = {
  users: (page: number) => request<Page<AdminUser>>('GET', `/admin/users?page=${page}`),
  setRole: (id: number, role: Role) =>
    request<{ user: AdminUser }>('PUT', `/admin/users/${id}/role`, { role }).then((r) => r.user),
  deleteUser: (id: number) => request<null>('DELETE', `/admin/users/${id}`),
  deleted: <K extends DeletedKind>(kind: K, page: number) =>
    request<Page<DeletedItems[K]>>('GET', `/admin/deleted/${kind}?page=${page}`),
  restore: (kind: DeletedKind, id: number) => request<unknown>('POST', `/admin/deleted/${kind}/${id}/restore`),
}
