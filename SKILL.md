---
name: paragon
description: Research and reason about games. Use for game rules, mechanics, puzzles and deduction, balancing, player experience, playtests, procedural levels, agents, multiplayer and simulation. Retrieve evidence, explore design alternatives and test a concrete hypothesis.
---

Start from a player’s decision or a symptom, before choosing a fix. Run commands from this directory.

- Use `./paragon ask "question"` for semantic retrieval. Without the encoder, use `./paragon find "short phrase"`. If results drift, retry with a short symptom. For discovery use `./paragon tree` or `./paragon guides`, then pass a domain or guide ID to go deeper.
- Open the most relevant `./paragon show ID`. Look for a competing explanation in the related entries or `./paragon near ID`. Check the boundary against the actual rules, version and players.
- Prefer a small experiment that distinguishes the explanations. Show the consequence in a concrete play state. Pair an observable check with a question only a player or reasoned review can answer.
- Cite the underlying author, link and section beside the supported finding. Mark your adaptation as a proposal. A similar passage is a lead. If evidence is missing or version-sensitive, verify at the source before making a claim.

For automation, append `--json`. For extending the collection see [the maintenance notes](README.md).
