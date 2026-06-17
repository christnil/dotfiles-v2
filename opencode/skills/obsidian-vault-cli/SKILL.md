---
name: obsidian-vault-cli
description: Manage the user's Obsidian vault via the `obsidian` CLI — create, read, edit, search notes, apply templates, and manage properties following the Steph Ango vault philosophy.
---

## When to Apply

- User asks to create, read, edit, search, or organize Obsidian notes
- User mentions their vault, notes, journal, clippings, references, or templates
- User asks to log something (book, movie, meeting, trip, workout, etc.)
- User asks to search or query their knowledge base
- User asks to manage tasks, daily notes, or weekly reviews
- Any task involving the `obsidian` CLI

## Vault Philosophy

This vault follows the [Steph Ango vault system](https://stephango.com/vault):

- **One vault for everything** — never split into multiple vaults
- **Flat structure** — avoid folders for organization; use `categories` property instead
- **Links over hierarchy** — use internal links `[[...]]` profusely
- **Pluralize always** — tags and categories are always plural (e.g., `#workouts`, `[[Books]]`)
- **YYYY-MM-DD dates** — everywhere
- **7-point rating scale** — 7=Perfect, 6=Excellent, 5=Good, 4=Passable, 3=Bad, 2=Atrocious, 1=Evil
- **Speed and laziness** — minimize overhead; templates do the heavy lifting

## Vault Structure

The active vault is `chris-reworked`. No `vault=` parameter needed.

### Folders

| Folder | Purpose |
|--------|---------|
| `/` (root) | Personal notes: journal, essays, evergreen notes, projects, meetings |
| `References/` | Things outside the user's world: books, movies, places, people, podcasts |
| `Clippings/` | Content written by others (articles, essays) |
| `Attachments/` | Images, audio, video, PDFs |
| `Daily/` | Daily notes named `YYYY-MM-DD.md` |
| `Templates/` | Note templates |
| `Templates/Bases/` | Base view definitions for categories |

### Where to place new notes

- **Personal thoughts, projects, meetings, journals** → root `/`
- **External references (books, movies, restaurants, people, places)** → `References/`
- **Clipped articles/essays by others** → `Clippings/`
- **Daily notes** → use `obsidian daily` commands (auto-placed in `Daily/`)

## CLI Reference

The CLI is invoked as `obsidian <command> [options]`.

### Core Operations

#### Search
```bash
obsidian search query="search text"
obsidian search query="text" path="References" limit=10
obsidian search:context query="text"              # includes matching lines
obsidian search query="text" format=json
```

#### Read
```bash
obsidian read file="Note Name"                    # by name (like wikilinks)
obsidian read path="References/Book Title.md"     # by exact path
obsidian daily:read                               # today's daily note
```

#### Create
```bash
obsidian create name="Note Name" template="Book Template"
obsidian create name="Note Name" path="References/Note Name.md" template="Book Template"
obsidian create name="Note Name" content="# Title\n\nBody text"
obsidian unique name="Quick thought"              # timestamped unique note
```

#### Edit (append/prepend)
```bash
obsidian append file="Note Name" content="New content at end"
obsidian prepend file="Note Name" content="New content at top"
obsidian daily:append content="- Something happened today"
obsidian daily:prepend content="## Morning\n\nThoughts"
```

#### Properties
```bash
obsidian property:set file="Note" name="rating" value="6" type=number
obsidian property:set file="Note" name="genre" value="[[Sci-fi]]" type=list
obsidian property:set file="Note" name="author" value='["[[Author One]]", "[[Author Two]]"]' type=list
obsidian property:read file="Note" name="rating"
obsidian property:remove file="Note" name="obsolete"
obsidian properties file="Note"                   # list all properties on a file
```

> **Multi-value lists:** A plain comma-separated string like `value="[[A]], [[B]]"` is stored
> as ONE item. To set multiple list items, pass a JSON array:
> `value='["[[A]]", "[[B]]"]'` (use single quotes around the JSON to avoid shell escaping issues).

#### Tasks
```bash
obsidian tasks todo                               # list incomplete tasks
obsidian tasks file="Project Name" todo           # tasks in specific file
obsidian tasks daily todo                         # today's tasks
obsidian task file="Note" line=5 done             # mark task done
obsidian task file="Note" line=5 toggle           # toggle task
```

#### Templates
```bash
obsidian templates                                # list all templates
obsidian template:read name="Book Template"       # preview template content
obsidian template:read name="Book Template" resolve title="Dune"  # with vars resolved
obsidian template:insert name="Book Template"     # insert into active file
```

#### Navigation & Info
```bash
obsidian backlinks file="Note Name"               # what links here
obsidian tags counts sort=count                   # all tags with usage counts
obsidian files folder="References"                # list files in folder
obsidian file file="Note Name"                    # file metadata
obsidian outline file="Note Name"                 # heading structure
```

#### Bases (structured queries)
```bash
obsidian bases                                    # list all bases
obsidian base:query file="Books" format=json      # query a base
obsidian base:query file="Books" view="Unrated" format=json
obsidian base:create file="Books" name="New Book" # create item in base
```

## Templates & Categories

When creating notes, always use the appropriate template. Templates set the correct `categories` property and frontmatter structure.

### Key Templates and Their Properties

| Template | Category | Location | Key Properties |
|----------|----------|----------|----------------|
| Book Template | `[[Books]]` | References/ | author, genre, pages, isbn, year, rating, topics, via |
| Movie Template | `[[Movies]]` | References/ | genre, director, cast, runtime, rating, year, imdbId |
| Show Template | `[[Shows]]` | References/ | genre, year, cast, rating |
| Podcast Template | `[[Podcasts]]` | References/ | host, rating |
| Contact Template | `[[People]]` | References/ | phone, twitter, org |
| Restaurant Template | `[[Places]]` | References/ | type=`[[Restaurants]]`, loc, rating |
| Place Template | `[[Places]]` | References/ | type, loc, rating |
| Recipe Template | `[[Recipes]]` | Root or References/ | cuisine, type, ingredients, author, url, rating |
| Meeting Template | `[[Meetings]]` | Root | type, date, org, loc, people, topics |
| Project Template | `[[Projects]]` | Root | type, org, start, year, url, status |
| Journal Template | — | Root | tags: note, journal |
| Evergreen Template | — | Root | tags: 🌲 |
| Daily Note Template | — | Daily/ | tags: daily; workout, work, family, health, energy |
| Weekly Note Template | — | Root | tags: weekly; sections: TODO, Upcoming, Notes |
| Clipping Template | `[[Clippings]]` | Clippings/ | author, url, published, topics |
| Trip Template | `[[Trips]]` | Root | start, end, loc |
| Conference Session Template | `[[Conference sessions]]` | Root | conference, speaker, topics, rating |
| Workout Template | workouts | Root | type; tags: workouts |

### Common Properties (most used)

- `categories` — primary organization (links to category note, e.g., `[[Books]]`)
- `created` / `last` — dates in YYYY-MM-DD
- `rating` — integer 1-7
- `author` — list of authors/creators
- `genre` — list of genres
- `topics` — list of topic links
- `type` — sub-categorization (list)
- `org` — organization
- `loc` — location
- `via` — how discovered/recommended by
- `url` — external link

### Common Tags

- `#read` (527) — read/consumed items
- `#conferences`, `#events`, `#sessions` — event tracking
- `#categories` — category overview notes
- `#daily`, `#weekly`, `#monthly` — periodic notes
- `#workouts` — exercise logs
- `#clippings` — saved articles
- `#ai` — AI-related
- `#places` — location notes
- `#🌲` — evergreen notes
- `#to-read` — reading list
- `#note`, `#journal` — personal writing

## Rules

1. **Always use the active vault** — do not pass `vault=` unless explicitly asked to target another vault.
2. **Use templates when creating** — always specify `template=` for structured notes. Match the template to the content type.
3. **Place notes correctly** — personal notes in root, external references in `References/`, clipped content in `Clippings/`.
4. **Pluralize tags and categories** — always use plural forms: `#workouts` not `#workout`, `[[Books]]` not `[[Book]]`.
5. **Use YYYY-MM-DD for all dates** — in properties and in content.
6. **Use wikilinks** — reference other notes with `[[Note Name]]` syntax inside content.
7. **Quote values with spaces** — `file="My Note"`, `query="search term"`.
8. **Use `\n` for newlines** — in `content=` values for multi-line content.
9. **Prefer `file=` over `path=`** — file resolves by name (like wikilinks); path requires exact folder/note.md.
10. **Set properties with correct types** — use `type=number` for ratings, `type=list` for arrays, `type=date` for dates.
11. **Multi-value lists require JSON array syntax** — `value='["[[A]]", "[[B]]"]'`. A comma-separated string like `"[[A]], [[B]]"` creates a single item, not two.
12. **Use `search:context`** — when you need to see matching lines, not just file names.
13. **Use `base:query`** — for structured queries against categories (Books, Movies, etc.) rather than raw search.
14. **For bulk operations** — chain multiple CLI calls; there is no batch mode.
15. **Rating scale** — when asked to rate: 7=Perfect, 6=Excellent, 5=Good, 4=Passable, 3=Bad, 2=Atrocious, 1=Evil.

## Workflow Examples

### Log a book
```bash
obsidian create name="Dune" path="References/Dune.md" template="Book Template"
obsidian property:set file="Dune" name="author" value="[[Frank Herbert]]" type=list
obsidian property:set file="Dune" name="year" value="1965" type=number
obsidian property:set file="Dune" name="genre" value="[[Sci-fi]]" type=list
obsidian property:set file="Dune" name="rating" value="7" type=number
obsidian append file="Dune" content="A masterpiece of world-building and political intrigue."
```

### Create a meeting note
```bash
obsidian create name="Sprint Planning 2025-01-15" template="Meeting Template"
obsidian property:set file="Sprint Planning 2025-01-15" name="people" value='["[[Alice]]", "[[Bob]]"]' type=list
obsidian property:set file="Sprint Planning 2025-01-15" name="org" value="[[Acme Corp]]"
obsidian append file="Sprint Planning 2025-01-15" content="## Agenda\n\n- Review backlog\n- Assign stories\n\n## Notes\n\n- Decided to prioritize auth work"
```

### Quick journal entry
```bash
obsidian create name="Reflections on complexity" template="Journal Template"
obsidian append file="Reflections on complexity" content="Today I realized that [[complexity]] grows faster than we expect..."
```

### Search and read
```bash
obsidian search query="kubernetes" path="References" limit=5
obsidian read file="Kubernetes Patterns"
obsidian backlinks file="Kubernetes Patterns"
```

### Daily workflow
```bash
obsidian daily:read                               # check today's note
obsidian daily:append content="- Had coffee with [[Alice]]"
obsidian tasks daily todo                         # check today's tasks
```

## References

- [Steph Ango's Vault System](https://stephango.com/vault)
- [Vault Template Repo](https://github.com/kepano/kepano-obsidian)
- CLI help: `obsidian help` or `obsidian help <command>`
