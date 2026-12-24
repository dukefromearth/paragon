# Paragon

A local research atlas for designing, implementing and evaluating games. Start with a situation, inspect a finding, then change a rule or run an experiment. Every entry separates evidence from a proposed intervention, a worked example, an observable check, a judgment and a boundary.

## Install

On macOS or Linux, keep one checkout and link the command from a directory on your PATH. Use Python 3.10 or newer with SQLite FTS5.

```sh
git clone https://github.com/dukefromearth/paragon.git "$HOME/.local/share/paragon"
cd "$HOME/.local/share/paragon"
mkdir -p "$HOME/.local/bin"
ln -s "$PWD/paragon" "$HOME/.local/bin/paragon"
./paragon check
```

With `~/.local/bin` on PATH, run `paragon tree` from any directory. For semantic search, see [encoder setup](#encoder-setup-on-a-new-machine). To update a clean checkout, use `git -C "$HOME/.local/share/paragon" pull --ff-only` and run `paragon check`.

To share this checkout with agents, link it in their skill directories. Select the directories your hosts use. The shared directory works for Codex and Gemini CLI. Claude Code and Antigravity have separate locations.

```sh
for skills in "$HOME/.agents/skills" "${CLAUDE_CONFIG_DIR:-$HOME/.claude}/skills" "$HOME/.gemini/config/skills"; do
  mkdir -p "$skills"
  if [ ! -e "$skills/paragon" ] && [ ! -L "$skills/paragon" ]; then
    ln -s "$HOME/.local/share/paragon" "$skills/paragon"
  fi
done
```

Start a new agent session to pick up [the skill](SKILL.md).

## Open

Double-click [Paragon.html](Paragon.html). This single file works offline. The tree opens from a domain to a topic to an entry. Press `/` to search by keyword. Filter by domain or evidence type. Click a source title to visit the original publication. **Similar entries** uses stored vectors locally. **Investigations** connects decisions across disciplines. **Interactive examples** lets you change a dry streak, a compounding lead, seating constraints, a picture-puzzle clue or the goal that decides a tournament.

For **semantic questions** run the following from this folder. The local server opens a private loopback URL and reuses the loaded model. Press Control-C to stop.

```sh
./paragon serve
```

## Terminal and agents

Use Python 3.10 or later with SQLite FTS5. On systems without executable permissions use `python3 paragon` in place of `./paragon`. All reading commands except `ask` and `serve` work with the standard library and supplied files. [SKILL.md](SKILL.md) is an optional skill for agents. Copy this whole folder as `paragon` to an agent’s skill directory to enable it.

```sh
./paragon tree
./paragon tree logic
./paragon tree logic 'Picture logic'
./paragon guides cooperate
./paragon find 'alpha player'
./paragon ask 'Our first win makes a comeback impossible'
./paragon ask 'Is guessing necessary?' --domain strategy --facet review
./paragon show nonogram-overlap
./paragon near belief
./paragon sources 'Harris' --json
./paragon check
python3 -m unittest
```

Append `--json` to a reading command. `find` and `ask` accept `--domain`, `--kind` and `-n`. A semantic match can be based on the question, evidence, design, review or source metadata. Use `--facet topic|evidence|design|review` to restrict the vector comparison. Keywords still apply. The score ranks results. It cannot establish evidence quality or likelihood. A warning flags semantic queries without matching terms. Search will return nearby entries even for a question outside the atlas. Check the citations.

## Encoder setup on a new machine

The supplied database already contains the embeddings. Model weights are separate. For new query embeddings or a rebuild, install the optional dependency and allow a one-time download of the pinned public model. Use a virtual environment if preferred.

```sh
python3 -m pip install -r requirements.txt
python3 -c 'import vectors; vectors.encoder(download=True)'
./paragon serve
```

Normal search and rebuilds use only local files. No query goes to a model provider. The server binds to 127.0.0.1, accepts search only from its own page and serves no filesystem paths. Queries appear in the browser URL fragment and can remain in local history. Following an external reference visits its publisher.

## Add research

1. In `data/`, add to a relevant JSON file or copy its structure into a new domain file with a short lowercase slug. Give the domain a title and an opening question. Groups are derived from entries. Source IDs are local to a file, entry IDs are global.
2. Read the original work. Record title, author or organization, year or n.d., a direct URL and a precise section, rule, page or version. Keep a narrowly supported paraphrase. For a joint claim indicate which author supports which part. Do not paste entire texts. Put rejected leads under `excluded` with a reason.
3. Start from an existing entry. Include a diagnostic question, a finding and its evidence type, your proposed move, a worked state, a test, a judgment and the scope limit. Add the terms a player would actually say. Link to other entry IDs in `see`. Each new source needs a finding. Add a cross-domain investigation in `paths.json` if it helps discriminate hypotheses.
4. Run `./paragon build`, then `./paragon check` and `python3 -m unittest`. Reopen the HTML. Try the original question and an unfamiliar paraphrase. Review the cited passage and what the user would do with it. Search ranking alone cannot validate advice.

## Data and retrieval

- [Research notes and trial results](RESEARCH.md) explain the selection and limitations. The complete source ledger lives alongside findings in `data/*.json`. The HTML Sources tab and CLI provide reverse links.
- `catalog.py` validates identifiers, required text, evidence types, cross-links, citations and steps. It emits four bounded passages per entry, plus source metadata, domain overviews and investigations. Exclusion records are retained separately and kept out of retrieval.
- `vectors.py` uses [all-MiniLM-L6-v2](https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2) at revision `fa97f6e7cb1a59073dff9e6b13e2715cf7475ac9`. It rejects overlong passages before encoding. The model card describes 384 dimensions and a default 256 word-piece limit. The model is English oriented.
- `paragon.db` contains `cards`, `sources`, `citations`, `terms` (FTS5), `metadata` and `vectors(owner, facet, passage, embedding)`. Embeddings are normalized little-endian float32. Each evidence owner joins to citations via the entry ID. The index is rebuilt atomically. Changed data triggers a rebuild request instead of searching stale entries.
- `search.py` ranks exact cosine matches, SQLite BM25 and matching phrases. Related entries use averaged vectors. `web/` compiles to one portable HTML file with a smaller quantized vector per entry and its own keyword search. Results can differ between modes. Start `serve` to use the full semantic index in a browser.

This is a curated edition. It does not contain complete copyrighted publications, proprietary game data or a claim to cover every genre, culture or version. Some sources require a browser or publisher access.
