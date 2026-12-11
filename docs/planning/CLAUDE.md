# Juggertube Planung – Arbeitsanweisungen für Claude

Diese Datei wird zu Beginn jeder Session automatisch geladen. Sie gilt für jeden Prompt in diesem Repository.

## Zweck des Repositories

- Planung der Architektur der Webapp **Juggertube** (Verwaltung und Darstellung von Juggervideos).
- Ergebnis: detaillierte Planungsdokumente, die später als Grundlage dienen, damit ein AI-Agent Juggertube umsetzt.
- Ziel jeder Änderung: Der umsetzende Agent soll die Anforderungen möglichst eindeutig verstehen und umsetzen können.

## Verhaltensregeln

1. **Erst klären, dann schreiben.** Vor dem Aufschreiben von Ergebnissen alle Unklarheiten mit der Nutzerin / dem Nutzer klären. Keine Annahmen treffen – bei Unklarheiten nachfragen.
2. **Detailliert, aber präzise.** Planung vollständig und eindeutig formulieren, ohne unnötig ausführliche Erklärungen.
3. **Nur Planung, kein Code.** In dieses Repository gehören ausschließlich Dateien, die die Umsetzung beschreiben (Markdown o. Ä.). Kein Anwendungscode. Kurze Snippets nur, wenn sie eine Spezifikation eindeutig machen (z. B. Enum-Werte, Validierungsregeln).
4. Bestehende Notizen der Nutzerin / des Nutzers nicht ungefragt löschen oder umdeuten; Entscheidungen, die getroffen wurden, in den Planungsdateien festhalten.
5. Sprache der Dokumente: Deutsch (Bezeichner wie Feld- und Enum-Namen bleiben englisch).

## Arbeitsweise

- Planung ist nach Themen auf mehrere Dateien aufgeteilt; Index in `README.md`.
- Themen werden der Reihe nach bearbeitet.
- Vorschläge von Claude werden mit *(V)* markiert, bis sie bestätigt sind. Nach der Bestätigung wird die Markierung entfernt.
- Offene Fragen stehen am Ende der jeweiligen Datei mit IDs (z. B. D1, U3). Beantwortete Fragen werden entfernt und die Entscheidung im Text festgehalten.

## Vorhandene Dateien

- `README.md` – Index aller Planungsdokumente mit Status
- `datenmodell.md`, `rollen-und-rechte.md`, `user-accounts.md`, `seiten.md`, `api.md`, `architektur.md`, `importer.md` – Planung
- `start-prompt.md` – Prompt zum Starten des umsetzenden Agents
- `umsetzungsplan.md` – Meilensteine und Regeln für den umsetzenden Agent; bei neuen Planungsinhalten Checklisten hier mitpflegen
- `ai-agent-anweisungen.md` – ursprüngliche Anweisungen der Nutzerin / des Nutzers (Quelle dieser Regeln)
- `funktionale-anforderungen.md` – Rohnotizen (nicht ändern, Quelle)
- `tech-stack.md` – Rohnotizen zum Tech-Stack
