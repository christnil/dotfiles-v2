---
  name: daily-calendar
  description: "Skapa dagliga kalenderanteckningar från Microsoft 365 via Graph API"
---

## Skill: daily-calendar

**Base directory**: /Users/jblb/dryg-code/thinking-workspace/.agents/skills/daily-calendar

## När ska denna skill användas
Använd denna skill för att skapa dagliga kalenderanteckningar från Microsoft 365. Skillen hämtar möten via Microsoft Graph och formaterar dem som Markdown med wiki-länkar.

## Vad skillen gör
- Hämtar kalenderhändelser för ett specifikt datum via MS Graph
- Skapar wiki-länkar till möten: `[[/Calendar/YYYY/MM month/DD/slug|Titel]]`
- Skapar wiki-länkar till deltagare: `[[/Atlas/ppl/namn|Namn]]`
- Tar bort Teams-metadata (allt efter `___` i notes)
- Extraherar URLs från mötesbeskrivningar
- Skapar en daglig note med frontmatter

## CLI-skript
```bash
python3 .agents/skills/daily-calendar/daily_calendar.py [YYYY-MM-DD]
```

Om inget datum anges används dagens datum.

## Användningsexempel

### Skapa daglig note för idag
```bash
python3 .agents/skills/daily-calendar/daily_calendar.py
```

### Skapa daglig note för specifikt datum
```bash
python3 .agents/skills/daily-calendar/daily_calendar.py 2026-02-02
```

### Visa bara kalenderhändelserna (ingen fil skapas)
```bash
python3 .agents/skills/daily-calendar/daily_calendar.py --dry-run 2026-02-02
```

## Output
Filen sparas i: `Calendar/YYYY/MM month/DD/YYYY-MM-DD Calendar.md`

## Formatering

### Möte med tid
```markdown
### 08:00 - 09:00 - [[/Calendar/2026/02 february/02/daily|Daily!]]

(med [[/Atlas/ppl/anna-andersson|Anna Andersson]], [[/Atlas/ppl/erik-eriksson|Erik Eriksson]])

> Mötesanteckningar här...
```

### Heldagshändelse
```markdown
### [[/Calendar/2026/02 february/02/semester|Semester]] (heldag)
```

## Beroenden
- Python 3.10+
- msal
- requests
- Token-cache från ms-graph-lite: `~/.ms-graph-lite-tokens.json`

## Se även
- `ms-graph-lite` - Underliggande Graph API-åtkomst
