export type EntityKind = 'tournaments' | 'teams' | 'channels'

export interface Tournament {
  id: number
  name: string
  city: string
  start_date: string
  end_date: string
  jtr_link: string | null
  is_deleted: boolean
  /** nur Auswahllisten und Verwaltung */
  aliases?: string[]
}

export interface Team {
  id: number
  name: string
  city: string | null
  is_deleted: boolean
  aliases?: string[]
}

export interface Channel {
  id: number
  name: string
  channel_link: string
  /** täglicher Import neuer Videos (importer.md) */
  auto_import?: boolean
  is_deleted: boolean
}

export type Entity = Tournament | Team | Channel

export type VideoCategory =
  | 'analysis' | 'awards' | 'highlights' | 'match' | 'other' | 'podcast'
  | 'reports' | 'song' | 'sparbuilding' | 'training'
export type GameSystem = 'nrw' | 'stones' | 'sets'
export type WeaponType = 'longsword' | 'qtip' | 'chain' | 'shield' | 'staff' | 'qwik'
export type VideoStatus = 'pending' | 'approved' | 'declined'

export interface UserRef {
  id: number
  username: string
}

export interface Video {
  id: number
  name: string
  category: VideoCategory
  video_link: string
  upload_date: string
  date_of_recording: string | null
  comment: string | null
  game_system: GameSystem | null
  weapon_type: WeaponType | null
  topic: string | null
  guests: string | null
  channel: Channel
  tournament: Tournament | null
  team_one: Team | null
  team_two: Team | null
  // nur eigene Einreichungen bzw. MODERATOR/ADMIN
  status?: VideoStatus
  uploader?: UserRef | null
  reviewed_by?: UserRef | null
  reviewed_at?: string | null
  created_at?: string
}

export interface Page<T> {
  items: T[]
  page: number
  per_page: number
  total: number
  pages: number
}
