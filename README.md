# Paragon

A local CLI for game design, simulation, player experience and logic puzzles. Every entry connects a cited finding with a proposed change, a worked example, a measurable check, a question for judgment and a limit.

```sh
paragon tree
paragon find "alpha player"
paragon ask "Why do players have to guess to finish a unique puzzle?"
paragon show deduction-path
paragon guides stuck
paragon examples nonogram-overlap len=6 run=4
```

## Install

Clone the repository once. It contains the research, original examples, complete SQLite index, vectors and the exact encoder weights and tokenizer. There is no startup download or remote lookup. Python 3.10+ with SQLite FTS5 can read, inspect, export and verify the complete collection. Only `ask` and `build` need the Python libraries in `requirements.txt`.

```sh
git clone https://github.com/dukefromearth/paragon.git "$HOME/.local/share/paragon"
cd "$HOME/.local/share/paragon"
mkdir -p "$HOME/.local/bin"
ln -s "$PWD/paragon" "$HOME/.local/bin/paragon"
./paragon check
```

With `~/.local/bin` on PATH, run `paragon` from any directory. To enable natural-language queries and rebuilds, run `python3 -m pip install -r requirements.txt` once in your chosen Python environment. The supplied index is ready for use without rebuilding. On a disconnected machine you can transfer the entire folder and use an environment with the libraries already installed. To update a clean Git installation, use `git -C "$HOME/.local/share/paragon" pull --ff-only` and run `paragon check`.

### Agent skill

Use one checkout for [the skill](SKILL.md) and the executable. On macOS and Linux the following links target the shared skills directory used by Codex and Gemini CLI, Claude Code and Antigravity. Skip locations you do not use.

```sh
for skills in "$HOME/.agents/skills" "${CLAUDE_CONFIG_DIR:-$HOME/.claude}/skills" "$HOME/.gemini/config/skills"; do
  mkdir -p "$skills"
  if [ ! -e "$skills/paragon" ] && [ ! -L "$skills/paragon" ]; then
    ln -s "$HOME/.local/share/paragon" "$skills/paragon"
  fi
done
```

Start a fresh session after installation.

## Read and export

| Command | Result |
| --- | --- |
| `paragon tree` | Domains, guiding questions and counts |
| `paragon tree logic 'Picture logic'` | Entries under a topic. Omit the topic to see the domain’s groups. |
| `paragon index` | The full hierarchy with every entry ID, title and evidence kind |
| `paragon index --json` | Entire collection, all indexed passage texts, example specifications, source ledger, exclusions, methods and encoder manifest |
| `paragon index --json --vectors` | Same collection with each passage’s full 384-component embedding |
| `paragon show nonogram-overlap` | Entry, precise citations, cross-links, tags, guides and matching example |
| `paragon sources 'Harris'` | Sources and their citing entry IDs. Accepts a title, author, section, URL, year or entry ID. Omit the query for all sources. |
| `paragon sources --excluded` | Excluded leads and reasons |
| `paragon notes` | Evidence definitions, research findings, limitations and validation notes |
| `paragon guides` | Decision paths. Pass an ID to follow one. |
| `paragon examples` | All five calculations with parameter names, defaults and ranges |
| `paragon examples carryover-incentives goals=4 carry=half` | Standings, qualifiers and points carried under an alternate rule |
| `paragon near belief --all` | All other entries ordered by similarity |
| `paragon check` | Verify local encoder assets, source relationships, stored text, passage coverage and vector dimensions |

Every command supports `--json`. Save a complete research export with `paragon index --json --vectors > paragon-index.json`. Keep the checkout itself to retain the executable examples and the encoder files.

`find` and `ask` accept `--domain`, `--kind`, `-n` and `--all`. Try `paragon find 'alpha player' --domain social --kind study`. With `ask`, use `--facet topic|evidence|design|review|example` to restrict vector comparison. Keywords still contribute. Ranking indicates similarity, not factual support. Questions without any keyword overlap receive a warning.

## What stays local

- The curated collection contains 191 entries, 198 reference records and 238 citation links across 8 domains. In JSON summaries, `citations` counts reference records and `citation_links` counts entry-to-source links. All findings, examples, evaluations, caveats, source locators and [research notes](RESEARCH.md) are included. URLs identify original works. No command opens or fetches them. Full third-party publications are outside this curated collection.
- `paragon.db` contains `cards`, `sources`, `citations`, `terms` (FTS5), `metadata` and `vectors(owner, facet, passage, embedding)`. The 984 normalized vectors cover four passages per entry, the 198 source descriptions, eight domain overviews, nine guides and five executable examples. Exclusions stay outside ranking.
- Search combines BM25, exact phrases and vector similarity. `near` compares the average of an entry’s stored vectors. Embeddings are little-endian float32. The bundled [MiniLM encoder](encoder/NOTICE.md) uses a 256 word-piece limit and is English oriented. Its [Apache license](encoder/LICENSE.txt) and file checksums are included.
- Reads need no account, network service, external data directory or shared model cache. Queries are not logged by Paragon. Your terminal may keep shell history.

## Add research

1. Add a card to an appropriate `data/*.json` file or copy the structure into a new domain. Domain names use lowercase slugs. Source IDs are local to a domain. Entry IDs are global.
2. Read the original work. Store its author, title, year, URL, section or version, and a narrowly supported paraphrase with the entry. Preserve disagreements and scope. Keep rejected leads in `excluded` with a reason.
3. Distinguish the proposal and example from the supported claim. Include player vocabulary, links to related IDs, something measurable and something that requires judgment. Use `paths.json` to connect questions across domains and `examples.py` for executable examples.
4. Run `./paragon build`, `./paragon check` and `python3 -m unittest`. Rebuilds use only the local encoder and replace the database after validation. Try a new paraphrase and inspect how the result would change the next decision.
