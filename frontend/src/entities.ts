import type { Entity, EntityKind, Tournament } from './api/types'

export interface EntityField {
  name: string
  type: 'text' | 'date' | 'url'
  required: boolean
}

/** Felder (datenmodell.md) und Spalten der Listenseiten (seiten.md) */
export const ENTITY_CONFIG: Record<EntityKind, { fields: EntityField[]; columns: string[] }> = {
  tournaments: {
    fields: [
      { name: 'name', type: 'text', required: true },
      { name: 'city', type: 'text', required: true },
      { name: 'start_date', type: 'date', required: true },
      { name: 'end_date', type: 'date', required: true },
      { name: 'jtr_link', type: 'url', required: false },
    ],
    columns: ['name', 'city', 'start_date', 'end_date'],
  },
  teams: {
    fields: [
      { name: 'name', type: 'text', required: true },
      { name: 'city', type: 'text', required: false },
    ],
    columns: ['name', 'city'],
  },
  channels: {
    fields: [
      { name: 'name', type: 'text', required: true },
      { name: 'channel_link', type: 'url', required: true },
    ],
    columns: ['name', 'channel_link'],
  },
}

/** Anzeige in Auswahllisten; Turniere mit Startdatum, da der Name allein nicht eindeutig ist */
export function entityLabel(kind: EntityKind, entity: Entity, formatDate: (d: string) => string): string {
  if (kind === 'tournaments') {
    return `${entity.name} (${formatDate((entity as Tournament).start_date)})`
  }
  return entity.name
}
