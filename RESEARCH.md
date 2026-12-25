# Indexing notes

## 25 December 2026

The local build covered 198 configured records at 197 download addresses. The input included 126 HTML pages, 61 PDFs and 10 Markdown or source files. Two record pairs shared identical extracted text, leaving 196 distinct texts. The PDFs contained 1,648 physical pages, one blank. The final database contains 7,018 passages with a vector for every passage.

This is a text index. The GDC entry contains its published session abstract and the playtest analysis entry contains the written introduction. The import did not transcribe recordings. Figures, interactive elements and tables can lose information. OCR can misread symbols and reading order, especially where a multi-column page also contains tables. No author, publisher, source URL or citation ledger is attached to results. Original wording can include references or bylines.

## Parsing choices

- **HTML.** Trafilatura 2.4.0 extracts the primary content and preserves headings, tables and code where possible. An earlier Beautiful Soup baseline returned usable text for 123 of 126 pages. Preprocessing the inputs before Trafilatura removed hidden authorization notices while retaining examples behind tabs and rules inside accordions. A nonempty result alone does not establish fidelity.
- **PDF.** PyMuPDF4LLM 2.3 interprets layout. On a two-column research paper, plain Poppler text interleaved lines that the layout pass separated. On image-only pages the importer uses Tesseract with local English data. During spot checks the scan of the motivation study retained the 128-study abstract. A separate column check recovered interleaved text in the three-column cooperation paper. Mixed layouts remain a limitation.
- **Structure.** markdown-it-py 4.4.0 identifies block boundaries. The chunker keeps the heading path, merges consecutive headings and short sibling instructions, and splits long blocks with the model tokenizer. Text stays within one page. Long code and tables can span passages. Expand context to inspect neighboring text.
- **Retrieval.** SQLite FTS5 uses BM25 with stemming. EmbeddingGemma 2 runs locally in text mode through Sentence Transformers 6.3.0. The encoder uses its search prompt for questions and the section heading for document context. Vectors are normalized in float32 after inference. The semantic ranking uses exact cosine similarity over 768 dimensions. The combined search fuses the two top-80 lists with reciprocal rank fusion and a constant of 60.

## Measuring retrieval

Run `.venv/bin/python evaluate.py` on an installed build. Each row of `probes.json` has a question, the expected document keys and a pattern for the relevant material. The evaluation reports a document match when a top-five result is in the target set. A passage match also requires the pattern in the returned text. A pattern can match incidental wording or miss a valid alternative explanation.

The first comparison used 16 questions and a subset of 22 distinct texts. At a 192-token limit, keyword, dense and combined search each returned a matching passage for 14 questions. At 384 tokens keyword search reached 15 and the other two reached 14. The build uses 384 tokens. In the full corpus, merging adjacent headings and short sibling instructions improved keyword matches from 11 to 13, and combined matches from 12 to 13. The final keyword, dense and combined rankings each matched 13 of 16 within five results, with different misses. Reranking the first 25 combined candidates with Ettin 32M v1 also gave 13, so that model is outside the runtime.

The probes informed tuning and are a regression check, not a held-out benchmark or a human assessment. In particular, the combined search missed the targeted passages on client-side hits, directing another player's moves and possible nonogram placements. Try narrower terminology, a topic or a different search mode when the first results miss the question.
