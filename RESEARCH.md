# Paragon research notes

## Research question

Which rule, representation or player experience should change when a game behaves differently from what its designer intended?

## Sources consulted

The [source index](Paragon.html#sources) maps each finding to its original document and locator. Run `./paragon sources --json` for the machine-readable index. Research covered original papers, developer accounts, published rules, source code, reference implementations, textbooks and practitioner guidance. The following works anchor the synthesis.

- [Hunicke, LeBlanc and Zubek, MDA](https://www.cs.northwestern.edu/~hunicke/MDA.pdf) and [Sicart, Defining Game Mechanics](https://gamestudies.org/0802/articles/sicart) for mechanics, behavior and experience.
- [Nishikawa and Toda, strategy-solvable Sudoku](https://arxiv.org/pdf/2005.14098) and [Conceptis, picture logic](https://www.conceptispuzzles.com/index.aspx?uri=puzzle/pic-a-pix/techniques) for deduction.
- [Harris, Hancock and Scott, asymmetric multiplayer](https://markhancock.ca/pmwiki/uploads/Publications/p350-harris.pdf) and [Csató, tournament incentives](https://arxiv.org/pdf/1712.04183) for interactions and competition.
- [GGPO](https://www.ggpo.net/), [Box2D simulation documentation](https://raw.githubusercontent.com/erincatto/box2d/v3.2.0/docs/simulation.md) and [the original WaveFunctionCollapse implementation](https://github.com/mxgmn/WaveFunctionCollapse) for implementation boundaries.

## Findings

- An action changes a system. The resulting play can still lead to different feelings among players. Separate the effect a developer can measure from the emotional response they intended. [MDA, pp. 1–2](https://www.cs.northwestern.edu/~hunicke/MDA.pdf) and [Bromley’s playtest analysis](https://gamesuserresearch.com/how-to-analyze-playtest-data/).
- The existence of a solution, uniqueness of a requested answer and reachability by a taught technique are different properties. The Sudoku paper formalizes the third for a defined set of deductions. Applying that distinction to other genres is our proposal. [Nishikawa and Toda, §§2–3](https://arxiv.org/pdf/2005.14098).
- Some pairs in an asymmetric game welcomed one leader. Counting who talks most cannot distinguish pressure from welcome delegation. [Harris et al., pp. 356–357](https://markhancock.ca/pmwiki/uploads/Publications/p350-harris.pdf#page=7).
- A carryover rule can make a smaller winning margin advantageous. Test the incentive over the full tournament. [Csató, worked counterexample](https://arxiv.org/pdf/1712.04183).
- Replaying a simulation and repeating an external credit are different operations. Trace an event through prediction, confirmation, storage and display. [GGPO, How Does It Work?](https://www.ggpo.net/) and [Featonby, idempotent API design](https://aws.amazon.com/builders-library/making-retries-safe-with-idempotent-APIs/).
- Local pattern agreement cannot establish a connected level. Separately evaluate whether the accepted levels elicit different plans. [Gumin, C1 and weak C2](https://github.com/mxgmn/WaveFunctionCollapse) and [Shaker, Smith and Yannakakis, §12.3](https://www.pcgbook.com/chapter12.pdf).

## Implications for the task

Three researchers worked in parallel with the lead. The data separates supported claims from proposals and subjective prompts. A second pass expanded social play, competition and puzzle construction. Entries preserve counterexamples and boundary conditions. Primary material is preferred, with textbooks and design essays identified as such. A year identifies the edition when known. No automated process upgrades a hypothesis into evidence.

Three fresh agents then used only a design question and the skill. Feedback drove these changes. The final column reports a rerun on the same questions after editing. This is a development check, not a held-out measure of generalization.

| Problem | First attempt | Change and rerun |
| --- | --- | --- |
| Five cells and one run of three | Found overlap. Uniqueness and taught deductions needed a second search. | Cross-linked the three concepts and added player vocabulary. All three appeared in the first three results. |
| A veteran directs every turn | Retrieved asymmetric roles. The paper’s observation about voluntary delegation was missing. | Added that finding and a private question. The entry ranked first and links to a guided investigation. |
| A remote hit briefly awards two coins | Rollback appeared sixth. The initial advice did not distinguish display and durable credit. | Added a separate entry and an idempotent request source. The new entry and rollback ranked first and second. |

Two further agents tried new tasks after those changes. One asked whether to keep results against qualifying rivals. The first match was `carryover-incentives`. The reviewer distinguished [the preprint, Proposition 3.1](https://arxiv.org/pdf/1712.04183#page=10) from [the published Proposition 1](https://link.springer.com/article/10.1007/s00291-022-00671-2). Both describe the same research. The [2026 EHF regulations, arts. 9.17 and 9.23–24](https://www.eurohandball.com/media/4nip5clj/17_regulations-mens-ehf-euro-2026.pdf#page=27) illustrate selective carryover. The atlas includes an original three-team example with different scoring rules.

The other asked how to spend a single change on 300 beatable maps that feel alike. The first match was `expressive-range`. The agent proposed looking for varied plans within the existing pool before changing generation rules. See [Togelius and Shaker, §2.3](https://www.pcgbook.com/chapter02.pdf#page=4) on representation. Five qualitative trials cannot estimate general accuracy. These were agent exercises, with no human playtest conducted.

The interactive examples are original illustrations. The checks cover the browser tree, source links, mobile layout, numeric examples and retrieval. They do not establish that any design is enjoyable.

## Open questions

- Will a new designer use these prompts to consider explanations that the author overlooked?
- Which representations best capture emotional and cultural variation beyond the cited samples?
- Which versioned rules or engineering details have changed since their cited editions?

## Assumptions

This edition prioritizes English-language retrieval, useful mechanisms and testable decisions over exhaustive collection. Different sections of a shared publication may have separate locators. Notes preserve useful findings with provenance, not complete source archives. Search snippets, blocked texts and tangential leads do not qualify as evidence. The Evidence guide lists recorded exclusions. The collection is manually curated, so new releases require another source review.

## Access and validation

Each retained entry links to its evidence, and the reverse index identifies every entry that uses a source. The 198 reference records point to 197 distinct URLs. Some records refer to different articles of the same rulebook or to multiple editions of one paper. These counts do not measure independent confirmations.

Direct scripted requests were blocked, timed out or challenged on several publisher and federation sites, including Reynolds’ steering paper and the tournament journal page. Those texts were consulted through web research by the research team. See the freely accessible arXiv version in the tournament entry if the journal page is unavailable. Entry notes, locators and examples remain available offline. The tool does not claim every external page will stay available.

Development checks covered all 191 entry views at a narrow mobile width, navigation, exact phrase ranking, source filtering, keyboard use, the five interactive examples and local semantic search. The included unit tests cover the portable data and retrieval contracts. They run without a browser or model download.
