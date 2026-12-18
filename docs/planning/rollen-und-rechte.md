# Rollen und Rechte

Status: festgelegt.

## Rollen

| Rolle | Beschreibung |
|---|---|
| Gast (nicht eingeloggt) | Keine Rolle in der DB |
| USER | Rechte wie Gast + eigene Kontoseite |
| MODERATOR | Inhalte verwalten und Videos freigeben |
| ADMIN | Alles von MODERATOR + Rollen vergeben + Nutzerkonten löschen + gelöschte Einträge sehen/wiederherstellen + CSV-Export |

- Jede Person kann sich selbst registrieren und startet als `USER`.
- Nur ADMIN ändert Rollen.
- Ein ADMIN darf einem anderen ADMIN die Rolle nicht entziehen.
- Es muss immer mindestens ein ADMIN existieren.
- Ein ADMIN darf sich selbst die Admin-Rolle entziehen, wenn danach noch mindestens ein anderer ADMIN existiert. Sonst wird die Änderung abgelehnt.
- Ein ADMIN darf Konten von USER und MODERATOR löschen (Soft Delete wie beim Selbstlöschen, siehe [user-accounts.md](user-accounts.md)). Andere ADMINs sind geschützt; das eigene Konto wird auf der Kontoseite gelöscht. Dadurch bleibt immer mindestens ein ADMIN übrig.
- Nutzerkonten können nicht gesperrt werden (vorerst).

## Rechtematrix

| Aktion | Gast | USER | MODERATOR | ADMIN |
|---|---|---|---|---|
| Freigegebene Videos, Turniere, Teams, Kanäle ansehen | ✓ | ✓ | ✓ | ✓ |
| Video einreichen (→ `PENDING`) | ✓ | ✓ | ✓ | ✓ |
| Eigene Kontodaten bearbeiten | – | ✓ | ✓ | ✓ |
| Status eigener Einreichungen sehen (Kontoseite) | – | ✓ | ✓ | ✓ |
| PENDING-/DECLINED-Videos sehen | – | – | ✓ | ✓ |
| Video freigeben / ablehnen | – | – | ✓ | ✓ |
| Listen von Turnieren, Teams, Kanälen sehen (Verwaltungsseiten) | – | – | ✓ | ✓ |
| Entitäten anlegen | – | – | ✓ | ✓ |
| Entitäten bearbeiten | – | – | ✓ | ✓ |
| Entitäten löschen (Soft Delete) | – | – | ✓ | ✓ |
| Gelöschte Entitäten und Nutzerkonten sehen / wiederherstellen | – | – | – | ✓ |
| Nutzerrollen ändern (außer anderer ADMINs) | – | – | – | ✓ |
| Nutzerkonten löschen (außer ADMINs und dem eigenen) | – | – | – | ✓ |
| Datenbank als CSV exportieren | – | – | – | ✓ |
| Nutzerkonten sperren | – | – | – | – |

„Entitäten“ = Tournament, Team, Channel, Video.

- Gelöschte Nutzerkonten (selbst oder von einem ADMIN gelöscht, siehe [user-accounts.md](user-accounts.md)) erscheinen bei ADMIN unter „Gelöschte Einträge“ und können wiederhergestellt werden; danach ist wieder ein Login möglich. Eine Eindeutigkeitsprüfung ist nicht nötig, da `username`/`email` gelöschter Accounts belegt bleiben.
- Wiederherstellen von Tournament, Team, Channel, Video: Eindeutigkeitsprüfung siehe [datenmodell.md](datenmodell.md).
