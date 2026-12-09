# Rollen und Rechte

Status: festgelegt.

## Rollen

| Rolle | Beschreibung |
|---|---|
| Gast (nicht eingeloggt) | Keine Rolle in der DB |
| USER | Rechte wie Gast + eigene Kontoseite |
| MODERATOR | Inhalte verwalten und Videos freigeben |
| ADMIN | Alles von MODERATOR + Rollen vergeben + gelöschte Einträge sehen/wiederherstellen |

- Jede Person kann sich selbst registrieren und startet als `USER`.
- Nur ADMIN ändert Rollen.
- Ein ADMIN darf einem anderen ADMIN die Rolle nicht entziehen.
- Es muss immer mindestens ein ADMIN existieren.
- Ein ADMIN darf sich selbst die Admin-Rolle entziehen, wenn danach noch mindestens ein anderer ADMIN existiert. Sonst wird die Änderung abgelehnt.
- Nutzerkonten können von MODERATOR/ADMIN nicht gesperrt oder gelöscht werden (vorerst).

## Rechtematrix

| Aktion | Gast | USER | MODERATOR | ADMIN |
|---|---|---|---|---|
| Freigegebene Videos, Turniere, Teams, Kanäle ansehen | ✓ | ✓ | ✓ | ✓ |
| Video einreichen (→ `PENDING`) | ✓ | ✓ | ✓ | ✓ |
| Eigene Kontodaten bearbeiten | – | ✓ | ✓ | ✓ |
| Status eigener Einreichungen sehen (Kontoseite) | – | ✓ | ✓ | ✓ |
| PENDING-/DECLINED-Videos sehen | – | – | ✓ | ✓ |
| Video freigeben / ablehnen | – | – | ✓ | ✓ |
| Entitäten anlegen | – | – | ✓ | ✓ |
| Entitäten bearbeiten | – | – | ✓ | ✓ |
| Entitäten löschen (Soft Delete) | – | – | ✓ | ✓ |
| Gelöschte Entitäten sehen / wiederherstellen | – | – | – | ✓ |
| Nutzerrollen ändern (außer anderer ADMINs) | – | – | – | ✓ |
| Nutzerkonten sperren / löschen | – | – | – | – |

„Entitäten“ = Tournament, Team, Channel, Video.
