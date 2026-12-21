# Plan C: Knowledge Base (Admin Articles and Better Davidson Retrieval): Implementation Plan (rev 2)

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:**
- Admins write short Bangla articles about **hospital-level facts** (opening hours, visiting rules, test preparation, payment methods, policies) for the agent to use.
- Admins can test which passages a question retrieves.
- Davidson can be re-ingested in sections as a new version. The new version is approved by hand after a side-by-side retrieval report.

**Architecture:**
- **Schema first.** `KnowledgeArticle` has a stored `content_hash`.
- **One Bangla-aware normaliser** is used for both indexing and queries.
- **`search()` fuses separate candidate lists** keyed by `(kind, pk)` with reciprocal-rank fusion: one cosine list across both sources, and one full-text list per source.
- **New book versions** are created by a `reingest_knowledge` command as unapproved copies that point to the version they replace. Approve-and-retire is a single locked transaction.

**Tech Stack:** Django, pgvector, Postgres full-text (`simple` config on normalised text), pypdf, Celery, Next.js.

**Spec:** `docs/superpowers/specs/2026-12-19-voice-agent-product-spec.md` (D5, D6). **Review:** `docs/superpowers/reviews/2026-12-19-egm-review-plan-c.md`; every blocker and major is resolved in the table at the end. Independent of Plans A and B.

## Global Constraints

- [ ] Tasks 1, 3–5, 7: require a facility FK on each new article and a facility picker in the platform editor and test search. Pass a server-resolved `facility_id=None` keyword to `search`; no context means no article candidates. Scope enabled articles before ranking in both indexes and include facility in cache keys. Test identical titles at two facilities, missing context, disabled articles and edits.
- [ ] For location use the selected facility's current directory address and its published article for directions. If ambiguous, ask which hospital. Never infer from an unrelated offer or medical book. Test directions after handoff and verify edits on the next query.

- Tests: `cd backend && uv run pytest`; `npm run typecheck`.
- **Routes:** everything lives under the existing `/api/v1/admin/knowledge/...` prefix (`knowledge/urls.py`). Platform admins only (`_require_platform_admin`), with an audit event for every change.
- **Embedding model and dimensions:** from `apps.ai.embeddings` (`model_id()`, 1024). Vectors from another model are never compared.
- **Article scope:** hospital-level facts only. **No doctor fees, doctor schedules or serial rules:** those come from live doctor data (spec D5). The form says so, and the article validator rejects text that names a doctor registered in `Practitioner.name`/`name_bn`.
- **Article limits:**
  - title ≤ 120 characters, answer ≤ 1200 characters
  - `category` ∈ `general, hours, lab, billing, emergency, policy`
  - `language` ∈ `bn, en`
- **The article validator** (`knowledge/article_rules.py`) rejects dose patterns (`\d+\s?(mg|ml|মিগ্রা|মিলি)`, the `বার/দিন` dosing phrases) and the Bangla and English drug names in `article_rules.DRUG_TERMS`, a list owned by this plan, starting with 40 common Bangladeshi brand and generic names.
- **Prompt budget:** `REFERENCE_PASSAGES = 3`, `REFERENCE_CHARS = 800`.
- **Bangla normaliser** `normalize_bn(text) -> str`, used for **both** indexing and querying:
  1. NFC
  2. remove ZWJ/ZWNJ
  3. Bangla digits → ASCII
  4. lowercase
  5. split on whitespace and punctuation (`[\s\p{P}]`, with the `regex` package if it's present; otherwise an explicit punctuation class including `।`)
  6. drop tokens shorter than 2 **characters as grapheme clusters, not code points**
  7. strip the common suffixes `গুলো, গুলি, দের, টা, টি, কে, তে, য়, ে, র, এর` once, longest first

## Review Focus

1. **A question with inflected Bangla words** ("ফাস্টিংয়ের আগে কী খাবো") must match the article titled "ফাস্টিং". *Test:* Task 2, `test_inflected_bangla_matches`.
2. **Two edits of the same article whose embedding tasks finish out of order.** Only the latest text's vector may remain. *Test:* Task 3, `test_out_of_order_embeds_keep_latest`.
3. **A chunk and an article that share a database id.** Both must survive the merge. *Test:* Task 4, `test_same_pk_chunk_and_article_both_returned`.
4. **The embedding service is down when an article is saved, but the query embedder works.** The article must still be found by keywords. *Test:* Task 4, `test_unembedded_article_found_by_fts`.
5. **Approving a new Davidson version while another admin approves the old one.** Exactly one version stays approved and searchable. *Test:* Task 6, `test_approve_supersede_is_atomic`.

---

### Task 1: Schema

**Files:**
- Modify: `backend/apps/knowledge/models.py`
- Create: a migration
- Test: `backend/tests/test_knowledge_schema.py`

**Interfaces (produces):**
- `KnowledgeArticle`:
  - `public_id`, `title`, `answer`, `category`, `language`, `enabled = True`
  - `content_hash: CharField(64)`, set in `save()` as sha256 of `normalize_bn`-independent raw `title + "\n" + answer`
  - `embedding: VectorField(1024, null)`, `embedding_model: CharField(100, blank)`, `embedded_hash: CharField(64, blank)`
  - `search_vector: SearchVectorField(null)`
  - `deleted_at: DateTimeField(null)`, a soft delete, so calls that cited the article keep its text
  - `updated_by`, `created_at`, `updated_at`
  - Indexes: HNSW cosine and GIN
- `KnowledgeChunk.section: CharField(255, blank=True)`
- `KnowledgeDocument`:
  - `chunking: CharField(10, default="page")`
  - `supersedes: FK("self", null, SET_NULL, related_name="superseded_by")`
  - `eval_report: JSONField(null)`
  - `sha256` stays unique but nullable, which is already the case

- [ ] **Step 1: Write the failing tests**
  - `test_article_hash_set_on_save`
  - `test_chunk_section_default_blank`
  - `test_document_supersedes_fk`
- [ ] **Step 2: Run them and confirm they fail**
- [ ] **Step 3: Implement, then run `makemigrations knowledge`**
- [ ] **Step 4: Run them, plus `tests/test_knowledge_*.py`, and confirm everything passes**
- [ ] **Step 5: Commit** with the message `feat(knowledge): articles, sections and version links schema`

### Task 2: Bangla normaliser and article rules

**Files:**
- Create: `backend/apps/knowledge/text.py` (`normalize_bn`, `query_terms`), `backend/apps/knowledge/article_rules.py`
- Test: `backend/tests/test_knowledge_text.py`

**Interfaces (produces):**
- `normalize_bn(text) -> str`: the normalised tokens joined by spaces.
- `query_terms(text) -> list[str]`: the unique normalised tokens, at most 40. It replaces `search._terms`.
- `validate_article(title, answer) -> list[str]`: a list of Bangla error messages, empty when the article is acceptable.

- [ ] **Step 1: Write the failing tests**
  - `test_bangla_word_not_split` ("পরীক্ষা" stays one token)
  - `test_inflected_bangla_matches` ("ফাস্টিংয়ের" → "ফাস্টিং")
  - `test_digits_converted`
  - `test_english_unchanged_behaviour` ("chest pains" → "chest", "pains")
  - `test_article_rules_reject_dose_drug_and_doctor_names`
- [ ] **Step 2: Run them and confirm they fail**
- [ ] **Step 3: Implement**
- [ ] **Step 4: Run them and confirm they pass**
- [ ] **Step 5: Commit** with the message `feat(knowledge): Bangla-aware normaliser and article rules`

### Task 3: Article service and safe embedding

**Files:**
- Create: `backend/apps/knowledge/articles.py`
- Modify: `backend/apps/knowledge/tasks.py`
- Test: `backend/tests/test_knowledge_articles.py`

**Interfaces (produces):**
- `save_article(*, data, user, article=None) -> KnowledgeArticle`, in one transaction:
  1. Validate.
  2. Save.
  3. Set `search_vector = to_tsvector('simple', normalize_bn(title))` weight A, plus `normalize_bn(answer)` weight B, computed in Python and written with `SearchVector(Value(...))`.
  4. Write the audit event.
  5. On commit: `embed_article.delay(public_id, content_hash)`.
- `delete_article(article, user)`: sets `deleted_at` and writes the audit event (with a snapshot of the title).
- `embed_article(public_id, expected_hash)` (Celery, `max_retries=5`, exponential backoff):
  1. Compute the vector.
  2. `updated = KnowledgeArticle.objects.filter(public_id=..., content_hash=expected_hash).update(embedding=vec, embedded_hash=expected_hash, embedding_model=model_id())`.
  3. `updated == 0` means the article changed after the task started: finish without retrying.

- [ ] **Step 1: Write the failing tests**
  - `test_create_sets_fts_and_queues_embed`
  - `test_validation_errors`
  - `test_out_of_order_embeds_keep_latest`
  - `test_embed_failure_retries_then_keeps_fts`
  - `test_soft_delete_audited`
- [ ] **Step 2: Run them and confirm they fail**
- [ ] **Step 3: Implement**
- [ ] **Step 4: Run them and confirm they pass**
- [ ] **Step 5: Commit** with the message `feat(knowledge): article service with race-safe embedding`

### Task 4: Unified search, and every consumer of it

**Files:**
- Modify:
  - `backend/apps/knowledge/search.py`
  - `backend/apps/triage/context.py` (`references_block`)
  - `backend/apps/triage/dialogue.py` (the `_grounded_explanations` quote check, the `page_number` reads, `_alnum`)
  - `backend/apps/documents/report_analysis.py` (the `page_number` reads)
  - `backend/apps/triage/models.py` (the `passage_ids` doc comment)
  - `backend/apps/knowledge/versioning.py` (`kb_version` includes articles)
- Test: `backend/tests/test_knowledge_unified_search.py`

**Interfaces (produces):**
- `search(query, limit=3, *, approved_only=True, document=None, include_articles=True, facility_id=None) -> list[dict]`. Each result is `{id: "chunk:<pk>"|"article:<pk>", kind, document_name, page_number: int|None, section: str|None, relevant_information, score}`. The `id` format changes, so `Turn.passage_ids` stores these strings from now on. Old integer ids are still read as `chunk:<id>`.
- **Candidate functions:**
  - `_vector_candidates(vec, scope)`: one list, cosine-ordered over chunks and articles together (two queries merged by distance, `CANDIDATES` = 20 in total). The same `KNOWLEDGE_MIN_SIMILARITY` applies to both.
  - `_fts_chunk_candidates(terms)`: the existing `english` config, with the existing exemption rule.
  - `_fts_article_candidates(terms)`: the `simple` config on normalised terms. Articles with no current embedding (`embedded_hash != content_hash` or the wrong model) are **exempt** from the vector gate, just like documents embedded with another model.
- **Fusion:** RRF with k=60 over these lists, keyed by `(kind, pk)`. Ties go to the higher vector similarity, then to chunks, then to the lower pk.
- `_scope` excludes retired documents and soft-deleted or disabled articles.
- `kb_version()` hashes the approved document ids plus the enabled article `content_hash` values.
- **`_alnum` grounding** keeps Unicode letters and marks (`ch.isalnum() or unicodedata.category(ch).startswith("M")`), so quotes in Bangla can be verified.

- [ ] **Step 1: Write the failing tests**
  - `test_same_pk_chunk_and_article_both_returned`
  - `test_unembedded_article_found_by_fts`
  - `test_disabled_and_deleted_excluded`
  - `test_retired_document_excluded`
  - `test_unrelated_query_returns_none`
  - `test_citation_formats` (`[title]`, `[doc › section, page n]`)
  - `test_reference_budget`
  - `test_bangla_quote_grounding`
  - `test_old_integer_passage_ids_still_resolve`
  - `test_kb_version_changes_with_article_edit`
- [ ] **Step 2: Run them and confirm they fail**
- [ ] **Step 3: Implement**
- [ ] **Step 4: Run `uv run pytest tests/test_knowledge_*.py tests/test_triage_knowledge_context.py tests/test_report_rag_pipeline.py` and confirm everything passes.** Update the asserts in `test_knowledge_rag.py:156-172` and `:183` for the new id format and article-aware version hash. Those are the only expected test edits.
- [ ] **Step 5: Commit** with the message `feat(knowledge): unified search over books and articles`

### Task 5: Article API and the admin test search

**Files:**
- Modify: `backend/apps/knowledge/views.py`, `backend/apps/knowledge/urls.py`
- Test: `backend/tests/test_knowledge_articles_api.py`

**Interfaces (produces):**
- `GET/POST /api/v1/admin/knowledge/articles` and `PATCH/DELETE /api/v1/admin/knowledge/articles/<uuid>` (delete is soft).
- `GET /api/v1/admin/knowledge/search` keeps its current default, which searches unapproved documents too (`views.py:161`). It gains `approved_only=1` to preview what callers would get, and returns `kind` and `section`.

- [ ] **Step 1: Write the failing tests**
  - `test_crud_platform_admin_only`
  - `test_toggle_enabled`
  - `test_search_default_unchanged` (keeps `test_knowledge_admin.py:119-124` green)
  - `test_search_approved_only_flag`
  - `test_returns_kind_and_section`
- [ ] **Step 2: Run them and confirm they fail**
- [ ] **Step 3: Implement, then regenerate the OpenAPI types**
- [ ] **Step 4: Run them and confirm they pass**
- [ ] **Step 5: Commit** with the message `feat(api): knowledge articles; approved-only preview in test search`

### Task 6: New book versions, compared and approved safely

**Files:**
- Create:
  - `backend/apps/knowledge/sections.py`
  - `backend/apps/knowledge/evaluation.py`
  - `backend/apps/knowledge/management/commands/reingest_knowledge.py`, `eval_knowledge.py`
  - `backend/apps/knowledge/fixtures/kb_eval.jsonl`
- Modify:
  - `backend/apps/knowledge/ingest.py` (chunking strategy; embedding prefix at the `embed_texts` call, `ingest.py:163`; the section is added to the full-text vector; a resume after a crash deletes this document's partial chunks before re-extracting)
  - `KnowledgeDocumentApproveView`, the `ingest_knowledge --approve` path
  - `backend/tests/kb.py` (`make_pdf(pages, *, outline=None, heading_sizes=None)`, built with pypdf, with no reportlab needed)
- Test: `backend/tests/test_knowledge_versions.py`

**Interfaces (produces):**
- `split_sections(reader) -> list[Section] | None`, trying three strategies in order:
  1. **`reader.outline`:** the PDF bookmarks give the section titles and pages. This is the preferred source.
  2. **Font sizes:** collect fragments with `visitor_text`, compute the effective size as `font_size × |matrix scale|`, group fragments into lines by y position, and drop lines repeated on more than 30% of pages (running heads). A heading is at least body size × 1.15 and under 90 characters.
  3. **`None`:** fall back to page chunking.

  `Section` carries the `path` and its **real** start and end pages. A chunk's page is the page where the chunk's first sentence occurs, tracked while chunking per page inside the section, never estimated.
- `reingest_knowledge --from <doc_public_id> --chunking section` creates an **unapproved** `KnowledgeDocument`: a copy of the metadata, the same `storage_key` file, `sha256=None`, `supersedes=<old>` and `chunking="section"`. It then queues ingestion.
- `evaluation.compare(old_id, new_id, cases) -> dict` runs both versions **in the same process with the same embedding model** and returns:
  - `{"old": hit, "new": hit, "n": 30, "per_case": [...]}`
  - A case is a hit when one of the top 3 passages from that document has a page within `expect_page_range ±1` **and** contains at least one `expect_terms` item, compared after `normalize_bn`.

  The result is saved to `new.eval_report`.
- **The approve rule for a document that has `supersedes` set**, inside `transaction.atomic()` with `select_for_update` on both rows:
  1. If `eval_report` is missing → 409 `{"error": "eval_required"}`.
  2. If `new < old - 1/n` (more than one case worse) → 409 `{"error": "worse", "old", "new"}`, unless the body has `{"force": true, "reason": "..."}`. The reason is required and recorded in the audit event.
  3. Approve the new version and set `retired_at` on the old one, in the same transaction.
- The CLI `--approve` calls the same service function, so the gate can't be skipped.
- **Gold cases** (`kb_eval.jsonl`, 30 lines, half in Bangla): drafted by the developer from the Davidson contents for the triage topics (chest pain, fever, gastric pain, headache, breathing difficulty, diabetes), and **reviewed by the clinical reviewer named in `KnowledgeDocument.reviewer_name`** before the first comparison. The file's sha256 is stored in `eval_report`, so a changed gold file is visible.
- **Before writing code: a spike.** Run `split_sections` on the real Davidson PDF in a shell and note which strategy fires and 10 sample section paths in this task's commit message. If neither strategy works, ship with page chunking plus the reingest/eval/approve machinery, which is still useful for later book editions.

- [ ] **Step 1: Write the failing tests**
  - `test_outline_sections_used_first`
  - `test_font_size_headings_skip_running_heads`
  - `test_no_headings_falls_back_to_pages`
  - `test_chunk_page_is_real_page`
  - `test_embedding_input_has_heading_prefix`
  - `test_reingest_creates_unapproved_copy`
  - `test_compare_same_run`
  - `test_approve_requires_eval`
  - `test_approve_blocked_when_worse_beyond_tolerance`
  - `test_force_requires_reason_and_audits`
  - `test_approve_supersede_is_atomic` (`transaction=True`, 2 threads)
  - `test_cli_approve_uses_gate`
  - `test_resume_clears_partial_chunks`
- [ ] **Step 2: Run them and confirm they fail**
- [ ] **Step 3: Do the spike, then implement**
- [ ] **Step 4: Run `uv run pytest tests/test_knowledge_*.py` and confirm everything passes.** The existing approve tests (`test_knowledge_admin.py:78-89`) cover documents without `supersedes` and must stay unchanged.
- [ ] **Step 5: Commit** with the message `feat(knowledge): section re-ingest, side-by-side eval and atomic supersede`

### Task 7: Knowledge admin page

**Files:**
- Modify: `src/app/[locale]/(admin)/knowledge/page.tsx`, `src/components/admin/KnowledgeDialogs.tsx`, `src/i18n/messages/knowledge.{bn,en}.json`
- Create: `src/components/admin/ArticleCard.tsx`, `src/components/admin/TestQuestionBox.tsx`

**Layout rules:**
- **Tabs:**
  - **Books:** the existing list plus the chunking type, a "supersedes" link and the eval report (old vs new, per-case hits). The 409 messages are shown, and Force asks for a reason.
  - **Articles.**
- **Test box:** at the top of both tabs, with a "What callers get" toggle (`approved_only=1`). Results show the kind, title or section, page, score and the first 300 characters.
- **Article cards:** one column under `sm`, two from `lg` up, with a category chip and an enabled toggle.
- **Dialog:** title, answer (with a counter up to 1200), category, language and enabled. Helper text: "Hospital-level facts only. Doctor fees and schedules come from the Doctors page. One topic per article; short sentences work best when read aloud. No medicines or doses." Validation errors are shown in Bangla.

- [ ] **Step 1: Build the page**
- [ ] **Step 2: Run `npm run typecheck`.** Expected: no errors.
- [ ] **Step 3: Check by hand at 375 px and 1280 px:** add a "ফাস্টিং" preparation article; the test question "ফাস্টিংয়ের আগে কী খাবো" finds it; disabling it removes it from "What callers get".
- [ ] **Step 4: Commit** with the message `feat(ui): knowledge articles, test box and version compare`

---

## Review resolution

| Finding | Resolution |
|---|---|
| B1 Bangla keyword search | `normalize_bn` and `query_terms` for indexing and queries (Tasks 2, 4) |
| B2 RRF key and config mix | `(kind, pk)` keys, separate candidate lists, defined fusion and tie-break (Task 4) |
| B3 No current hash; lost-update race | `content_hash` column; conditional UPDATE in `embed_article` (Tasks 1, 3) |
| B4 Search view default | Default kept; the new flag is `approved_only=1` (Task 5) |
| B5 Wrong paths | `/api/v1/admin/knowledge/...` everywhere |
| B6 No way to create a new version | `reingest_knowledge` with `supersedes` and `sha256=None` (Task 6) |
| M1 Task order | The schema is Task 1 |
| M2 FTS gate drops unembedded articles | Exemption in `_fts_article_candidates` (Task 4) |
| M3 Other consumers of search results | `dialogue.py`, `report_analysis.py`, `passage_ids` and `_alnum` are in Task 4 |
| M4 Versioning conflicts | `supersedes` FK, atomic locked approve/retire, CLI uses the same service, retired documents excluded (Tasks 4, 6) |
| M5 Null scores; force contract | `eval_required` 409; force body with a required reason (Task 6) |
| M6 Eval soundness | Same-run comparison, real pages, page ±1 plus a term, 1-case tolerance, clinician-reviewed frozen gold file (Task 6) |
| M7 Fragile heading detection | Outline first, effective size, line grouping, running heads dropped, spike first (Task 6) |
| M8 reportlab missing | `kb.make_pdf` extended with pypdf (Task 6) |
| M9 Prefix location, FTS, partial chunks | `ingest.py:163`, section added to FTS, partial chunks cleared on resume (Task 6) |
| M10 Traceability | `kb_version` includes articles; soft delete (Tasks 1, 3, 4) |
| M11 Validator unfit | Dedicated `article_rules` (Task 2) |
| M12 Articles contradict doctor data | Articles limited to hospital-level facts; doctor names rejected (Global Constraints, Task 2) |
