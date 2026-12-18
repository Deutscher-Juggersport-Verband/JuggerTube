import { request } from './client'
import type { Page, Video } from './types'

export type VideoInput = Record<string, string | number | null>

/** Parameter der Startseite; stehen 1:1 in der URL (seiten.md, Paginierung) */
export const LIST_PARAMS = ['name', 'team', 'team_id', 'tournament', 'tournament_id', 'category', 'channel_id', 'sort', 'page'] as const

export const videosApi = {
  list: (params: URLSearchParams) => {
    const query = new URLSearchParams()
    for (const key of LIST_PARAMS) {
      const value = params.get(key)
      if (value) query.set(key, value)
    }
    const qs = query.toString()
    return request<Page<Video>>('GET', qs ? `/videos?${qs}` : '/videos')
  },
  submit: (data: VideoInput) =>
    request<{ video: Video }>('POST', '/videos', data).then((r) => r.video),
  get: (id: number) => request<{ video: Video }>('GET', `/videos/${id}`).then((r) => r.video),
  update: (id: number, data: VideoInput) =>
    request<{ video: Video }>('PUT', `/videos/${id}`, data).then((r) => r.video),
  remove: (id: number) => request<null>('DELETE', `/videos/${id}`),
  approve: (id: number) => request<{ video: Video }>('POST', `/videos/${id}/approve`),
  decline: (id: number) => request<{ video: Video }>('POST', `/videos/${id}/decline`),
  review: (status: 'pending' | 'declined', page: number) =>
    request<Page<Video>>('GET', `/videos/review?status=${status}&page=${page}`),
  own: (page: number) => request<Page<Video>>('GET', `/account/videos?page=${page}`),
}
