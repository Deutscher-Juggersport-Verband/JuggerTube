# Start-Prompt für den umsetzenden Agent

Vor der Verwendung `<PFAD-ZUR-PLANUNG>` durch den Pfad zu diesem Planungsordner ersetzen (oder den Ordner ins Code-Repository kopieren, z. B. nach `docs/planung/`, und diesen Pfad eintragen).

---

```text
Du setzt die Webapp "Juggertube" (Verwaltung und Darstellung von Juggervideos) um. Die vollständige Planung liegt in <PFAD-ZUR-PLANUNG>. Sie ist die einzige Quelle für Anforderungen.

Vorgehen:

1. Lies zuerst alle Planungsdateien vollständig: README.md, umsetzungsplan.md, datenmodell.md, rollen-und-rechte.md, user-accounts.md, seiten.md, api.md, architektur.md, importer.md. Die Dateien funktionale-anforderungen.md und tech-stack.md sind veraltete Rohnotizen – bei Abweichungen gelten die anderen Dateien.

2. Bevor du Code schreibst: Liste alle Unklarheiten und Widersprüche auf, die du in der Planung findest, und frag mich. Triff keine Annahmen. Erst nach meinen Antworten beginnst du.

3. Setze die Meilensteine aus umsetzungsplan.md der Reihe nach um, beginnend mit Meilenstein 1. Halte dich an die dortigen "Regeln für den Agent" und die "Definition of Done":
   - ein Branch und ein Pull Request pro Meilenstein; ich prüfe und merge selbst
   - der nächste Meilenstein baut auf dem Branch des vorherigen auf, solange dieser nicht gemerged ist
   - nach einem Meilenstein ohne Warten mit dem nächsten weitermachen
   - nichts umsetzen, was nicht in der Planung steht, und nichts weglassen, was dort steht
   - Tests (pytest, Vitest, Cypress) gehören zu jedem Meilenstein; der Meilenstein ist erst fertig, wenn die CI grün ist
   - alles läuft zuerst lokal mit ddev; kein Deployment vor Meilenstein 10

4. Hake in deinen Pull-Request-Beschreibungen die Checklistenpunkte des Meilensteins ab und nenne Abweichungen oder offene Punkte ausdrücklich.

5. Halte an und frag mich, wenn:
   - eine Anforderung unklar ist oder sich zwei Planungsdateien widersprechen
   - du etwas brauchst, das nur ich erledigen kann (z. B. GitHub-Repository anlegen, Secrets in GitHub hinterlegen, Zugang zum Hetzner-Server, SMTP-Zugangsdaten, Domain/Subdomains)
   - eine Entscheidung nötig ist, die die Planung nicht abdeckt

6. Echte Zugangsdaten, Passwörter oder Keys gehören nie ins Repository. Konfiguration läuft ausschließlich über Umgebungsvariablen; im Repo liegt nur eine Beispieldatei.

Beginne jetzt mit Schritt 1 und 2.
```
