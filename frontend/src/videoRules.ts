import type { VideoCategory } from './api/types'

/** Regeln aus datenmodell.md (Validierung nach Kategorie); das Backend prüft dieselben Regeln. */
export const CATEGORIES: VideoCategory[] = [
  'match', 'analysis', 'awards', 'highlights', 'reports', 'sparbuilding', 'podcast', 'song', 'training', 'other',
]
export const GAME_SYSTEMS = ['nrw', 'stones', 'sets'] as const
export const WEAPON_TYPES = ['longsword', 'qtip', 'chain', 'shield', 'staff', 'qwik'] as const

export type ConditionalField =
  | 'game_system' | 'weapon_type' | 'topic' | 'tournament_id' | 'team_one_id' | 'team_two_id'

const RULES: Record<VideoCategory, { required: ConditionalField[]; optional: ConditionalField[] }> = {
  match: { required: ['game_system', 'tournament_id', 'team_one_id', 'team_two_id'], optional: [] },
  analysis: { required: [], optional: [] },
  awards: { required: [], optional: ['tournament_id'] },
  highlights: { required: [], optional: ['tournament_id'] },
  reports: { required: ['topic'], optional: [] },
  sparbuilding: { required: ['weapon_type'], optional: [] },
  other: { required: [], optional: ['tournament_id'] },
  podcast: { required: [], optional: [] },
  song: { required: [], optional: [] },
  training: { required: [], optional: [] },
}

export function isShown(category: VideoCategory | '', field: ConditionalField): boolean {
  if (!category) return false
  const rule = RULES[category]
  return rule.required.includes(field) || rule.optional.includes(field)
}

export function isRequired(category: VideoCategory | '', field: ConditionalField): boolean {
  return category !== '' && RULES[category].required.includes(field)
}
