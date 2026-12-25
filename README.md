# Paragon

Search game research, technical manuals, rulebooks and code on the local machine. Searches return passages of the indexed text with their section headings. Use a passage ID to read the surrounding argument, including across a page break.

```sh
paragon find "coyote time" -n 2
paragon ask "Why does the player blame the controls after losing?"
paragon tree experience
paragon show failure-audit -n 1
paragon show p123 --context 1
paragon near p123 -n 3
paragon guides stuck
paragon examples dry-spell tries=20 rate=10
```

Replace `p123` with a returned ID. Passage numbers are local to a build. `show` stays within the document when expanding context. Topic names from the earlier atlas still work. Their keywords select passages within the relevant documents. The five calculations run separately from the research.

## Install and populate

Use Python 3.12 with SQLite FTS5. The commands below start in a checkout. The first installation needs a network connection for packages, model weights and research documents.

```sh
uv venv --python 3.12
uv pip install -r requirements.txt
./paragon fetch
./paragon build
./paragon check
.venv/bin/python -m unittest
```

`fetch` reads the allowlist in `imports.json`. It skips existing text files. Use `fetch --refresh` to explicitly replace successful imports. Failed downloads and empty conversions report errors and leave existing files in place. Resolve failed imports before publishing a new build. A download can become unavailable when a publisher moves a document or restricts access.

`build` uses the local texts and model files. It verifies a temporary SQLite database before replacing `.research/paragon.db`. Missing inputs abort the build. The import list is separate from the database. The local text cache, index and downloaded weights stay out of Git.

For an offline machine, transfer the installation's `.research/` and `.models/` directories along with the checkout and install compatible packages locally. For plain text search only, the built database, Python standard library and command files suffice. Put the checkout on PATH or symlink its `paragon` executable into `~/.local/bin`. Point `~/.agents/skills/paragon` at the checkout for agent use.

## Search and verification

| Command | Result |
|---|---|
| `tree [domain]` or `index` | Available topics |
| `find QUERY` | BM25 keyword search over text and headings |
| `ask QUERY` | Keyword and local semantic rankings combined by reciprocal rank fusion |
| `show ID` | One passage, or matching passages for a topic |
| `near ID` | Nearest passages by normalized embedding similarity |
| `index --json` | The local collection as passage IDs, headings and text. Add `--vectors` for embeddings |
| `check` | SQLite, topic coverage and vector integrity checks |
| `.venv/bin/python evaluate.py` | Verify indexed text against the imported corpus and run the retrieval probes |

Use `-n` to limit search results and `--domain` on `find` or `ask` to restrict the search. Commands support `--json`. Agent-facing results have no attached citations, external links, author records or generated summaries. The text can mention authors or works as part of the original document. Older `sources`, `notes`, card-specific filters and the old card export have been retired.

Read [the indexing notes](RESEARCH.md) for parser limitations and how to interpret the evaluation.
