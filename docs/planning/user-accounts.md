# User-Accounts

Status: festgelegt.

## Grundlagen

- **Authentifizierung:** Server-Session mit Cookie (kein JWT). Sessions liegen serverseitig in MySQL (Tabelle `sessions`); im Cookie steht nur ein zufälliges Token, in der DB sein Hash. Beim Löschen eines Accounts werden alle seine Sessions beendet.
- **Registrierung:** offen für alle, Startrolle `USER`.
- **Login-Kennung:** `username` oder `email` (ein Eingabefeld, beides akzeptiert).
- **Passwortregel:** mindestens 10 Zeichen, keine weiteren Vorgaben.
- **Username-Regeln:** mindestens 3 Zeichen, darf kein `@` enthalten (damit die Login-Eingabe eindeutig als `username` oder `email` erkennbar ist), eindeutig.
- **Erster ADMIN:** wird über einen CLI-Befehl im Backend beim Setup angelegt (Eingabe: `username`, `email`, Passwort). Der Account gilt dabei direkt als bestätigt.

## Mailversand

- Versand über das SMTP-Postfach des Hosters.
- Anbindung im Backend ausschließlich über SMTP-Konfiguration per Umgebungsvariablen (Host, Port, User, Passwort, Absenderadresse), damit der Anbieter ohne Codeänderung gewechselt werden kann.
- Lokal (ddev) fängt Mailpit alle Mails ab.
- Mails werden in der Sprache versendet, die die Person in der Oberfläche gewählt hat (gespeichert in `User.language`; Sprachen siehe [seiten.md](seiten.md), S1). Bei Mails vor dem ersten Login (Registrierung, Passwort zurücksetzen) gilt die Sprache, die beim Auslösen aktiv war.

Versendete Mails:

| Mail | Auslöser | Link gültig |
|---|---|---|
| E-Mail-Bestätigung | Registrierung, Änderung der E-Mail, erneute Anforderung | 24 h |
| Passwort zurücksetzen | Anforderung über „Passwort vergessen“ | 1 h |

Links enthalten ein zufälliges Einmal-Token. In der DB wird nur der Hash des Tokens gespeichert, das Token wird nach Verwendung gelöscht.

## Abläufe

### Registrierung
1. Eingabe: `username`, `email`, Passwort + Wiederholung.
2. Account wird angelegt, Bestätigungsmail wird versendet.
3. Klick auf den Link (innerhalb 24 h) setzt `email_verified_at`.
4. Vor der Bestätigung ist **kein Login möglich**.
5. Bestätigungsmail kann erneut angefordert werden (neues Token, altes wird ungültig), z. B. über einen Link bei der entsprechenden Fehlermeldung im Login-Formular. Eingabe: E-Mail. Es erscheint immer dieselbe Meldung; die Mail geht nur an unbestätigte, nicht gelöschte Accounts.
6. Accounts, die 5 Tage nach der Registrierung noch nicht bestätigt sind, werden **endgültig** aus der Datenbank gelöscht (kein Soft Delete; `username` und `email` sind danach wieder frei). Täglicher Cron-Job, siehe [architektur.md](architektur.md).

### Login
1. Eingabe: `username` oder `email` + Passwort.
2. `locked_until` liegt in der Zukunft → Login abgelehnt. Fehlermeldung nennt, dass der Account gesperrt ist und bis wann (`locked_until`).
3. E-Mail nicht bestätigt → Login abgelehnt, Fehlermeldung im Formular.
4. Falsches Passwort → `failed_login_attempts + 1`. Beim 5. Fehlversuch: `locked_until = jetzt + 2 h` und `failed_login_attempts = 0` (nach Ablauf der Sperre wieder 5 Versuche).
5. Erfolg → `failed_login_attempts = 0`, `locked_until = NULL`, Session wird erstellt.

Fehlversuche werden nur pro Account gezählt (nicht pro IP). Bei einer Sperre wird keine Mail versendet, es gibt nur die Fehlermeldung im Anmeldeformular.

### Passwort zurücksetzen
1. Eingabe: E-Mail.
2. Es erscheint immer dieselbe Meldung („Falls ein Account existiert, wurde eine Mail versendet“), unabhängig davon, ob die Adresse registriert ist. Die Mail geht nur an bestätigte, nicht gelöschte Accounts.
3. Mail mit Link (1 h gültig), Token-Hash in `password_reset_hash`, Ablauf in `password_reset_expires_at`.
4. Neues Passwort setzen → `password_reset_hash` und `password_reset_expires_at` werden geleert.

### Kontoseite
- Bearbeitbar: `name`, `picture`, `username`, `email`, Passwort.
- `username` ändern: Eindeutigkeit wird geprüft.
- Passwort ändern und `email` ändern erfordern die Eingabe des aktuellen Passworts.
- `email` ändern: neue Adresse wird in `pending_email` gespeichert und muss per Bestätigungsmail (24 h) bestätigt werden. Bis dahin bleibt die alte Adresse gültig (Login, Mails). Nach Bestätigung: `email = pending_email`, `pending_email = NULL`.
- Liste eigener eingereichter Videos mit Status (siehe [rollen-und-rechte.md](rollen-und-rechte.md)).
- Account selbst löschen:
  - erfordert die Eingabe des aktuellen Passworts
  - Soft Delete (`is_deleted = true`), danach kein Login mehr möglich
  - `username` und `email` bleiben belegt (auch gelöschte Accounts zählen bei der Eindeutigkeitsprüfung)
  - der letzte ADMIN kann seinen Account nicht löschen
  - ein ADMIN kann gelöschte Accounts wiederherstellen (Seite „Gelöschte Einträge“, siehe [seiten.md](seiten.md))
- Ein ADMIN kann Accounts von USER und MODERATOR in der Nutzerverwaltung löschen: gleicher Soft Delete (alle Sessions enden, API-Keys greifen nicht mehr, eingereichte Videos bleiben erhalten), aber ohne Passwortabfrage. Regeln siehe [rollen-und-rechte.md](rollen-und-rechte.md).

### Profilbild
- Formate: JPG, PNG, WebP; maximal 2 MB.
- Wird beim Upload quadratisch auf 256×256 px zugeschnitten und auf dem Server gespeichert.
- Angezeigt: oben rechts in der Navigationsleiste und auf der Kontoseite.
- Ohne Bild: Platzhalter (leeres `div` mit Hintergrundfarbe) an derselben Stelle.
