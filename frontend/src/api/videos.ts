import { request } from './client'
import type { Page, Video } from './types'

export type VideoInput = Record<string, string | number | null>

export const videosApi = {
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
