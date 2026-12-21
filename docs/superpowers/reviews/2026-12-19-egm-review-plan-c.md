# Goldfish Review Report: Plan C (Knowledge)

**Target:** `docs/superpowers/plans/2026-12-19-plan-c-knowledge.md` (whole document)
**Context:** `docs/superpowers/specs/2026-12-19-voice-agent-product-spec.md` (D5, D6, D13)
**Verdict:** Needs revision. 6 blockers, 12 majors, 12 minors. The plan is sound in outline and reuses existing code correctly (RRF in `search.py`, `chunk_text`, approve/retire views, `_audit`). However, several claims about the existing code are wrong, and the Bangla keyword path does not work as written.

## Reviewer Status

| Reviewer | Status |
| --- | --- |
| `codebase-details` | completed |
| `design` | completed |
| `implementation-readiness` | completed |
| `structural` | completed |
| `zoom-out` | completed |
| `comprehension` | completed |
| `inventive-catalyst` | completed |
| `style` | not requested (optional) |

## Blockers

### B1. Bangla keyword search is broken before Postgres is involved - Blocker
* **Lens:** codebase-details, design, impl-readiness, inventive-catalyst
* **Scope:** Global Constraints, Task 1 step 2, Task 2, Review Focus 2-3
* **Problem:** `_terms()` (`search.py:21-22`) uses `re.findall(r"\w+")` with `len > 2`. Python's `\w` does not match Bangla vowel signs or the virama (Mn/Mc), so a word such as "জ্বর" gets split into fragments and the length filter then drops most of them. Separately, `simple` does no stemming, so inflected forms (ডাক্তারের, ডাক্তারকে) never match the base form. The "keyword search still finds it while embedding is down" guarantee therefore fails for Bangla.
* **Fix:**
  1. Tokenise on whitespace and punctuation, keeping combining marks. Use `regex` with `\p{L}\p{M}`, or the class `[\w\u0980-\u09FF]+`. Drop the `len > 2` rule for Bangla script.
  2. Add a shared `normalize_bn()` used both when indexing and when querying: NFC, strip ZWJ/ZWNJ, convert Bangla digits to ASCII, and optionally strip a short list of suffixes (এর, ের, কে, টা, টি, গুলো, দের).
  3. Optionally add a `pg_trgm` index for spelling variants, plus an admin `aliases` field.
  4. Add `test_bn_inflected_query_matches_fts`, using real conjunct words, with the query embedder working.
  5. Document the dependency on the database locale.

### B2. RRF merge collides across the two tables and is underspecified - Blocker
* **Lens:** codebase-details, design, impl-readiness, comprehension
* **Scope:** Task 2 (`search()`)
* **Problem:** The `ranked` dict in `search.py:39` is keyed by `chunk.pk`. Article pk 5 and chunk pk 5 would overwrite each other or have their scores added. Chunks use `SearchQuery(config="english")` (`search.py:55`, `ingest.py:97`) and articles use `simple`, so one query cannot serve both and `ts_rank` scores are not comparable. `_scope()` filters on `document__status`, which articles don't have. The plan does not say whether articles share the ranked lists or get their own. If they get their own, a weak article at rank 1 ties with the best chunk at 1/61.
* **Fix:**
  1. Key the merge by `(kind, pk)`. Expose `id` as `"chunk:<pk>"` or `"article:<public_id>"`.
  2. Write separate `_chunk_candidates` and `_article_candidates` functions, each with its own `SearchQuery`.
  3. Vector side: one list across both tables, ranked by raw cosine similarity (scores are comparable because the model is the same), with `KNOWLEDGE_MIN_SIMILARITY` applied to articles too.
  4. Full-text side: one list per source, each with its own cap (for example 20 chunks and 10 articles), fused with RRF k=60.
  5. Write down the tie-break order. Optionally cap answers at 2 articles.
  6. Add `test_pk_collision_chunk_and_article`, and assert the exact order in `test_article_and_chunk_merged_by_rrf`.

### B3. No stored current hash, and the embed write is not atomic (stale-embedding race) - Blocker
* **Lens:** codebase-details, design, impl-readiness, comprehension
* **Scope:** Task 1 (model, `embed_article`), Task 2 filter
* **Problem:** The filter `embedded_hash == current hash` cannot run in SQL, because only `embedded_hash` is stored. "Writes only if the hash still matches" is a read-then-`save()` sequence. A concurrent edit can still be overwritten, and a full `save()` in `save_article` can wipe a vector written in between. No retry limit or terminal state is given.
* **Fix:**
  1. Add a `content_hash CharField(64)` column, set in `save_article`, which uses `update_fields` that exclude the embedding fields.
  2. Filter with `embedded_hash=F("content_hash")`.
  3. Write with a compare-and-set: `filter(pk=..., content_hash=h).update(embedding=..., embedded_hash=h, embedding_model=model_id())`. Zero rows updated means "superseded, no retry".
  4. Retry policy: `autoretry_for=(EmbeddingError,)`, `retry_backoff=True`, `max_retries=5`.
  5. Add a test where two saves happen and their embed tasks finish out of order.

### B4. The search view's existing behaviour is misdescribed, and an existing test would break - Blocker
* **Lens:** codebase-details, impl-readiness
* **Scope:** Task 3 (search view, `include_unapproved`)
* **Problem:** `views.py:161` already calls `search(..., approved_only=False)` every time. Making `include_unapproved=1` the switch turns the default into approved-only. `test_test_search_works_on_an_unapproved_book_and_hides_internal_ids` (`test_knowledge_admin.py:119-124`) would then fail.
* **Fix:** Keep the default as is and add `approved_only=1` to imitate a real caller. Otherwise, state the default change and list that test as one to update. Also specify that articles are excluded when `document=` is set.

### B5. Endpoint paths are wrong - Blocker
* **Lens:** codebase-details
* **Scope:** Task 3
* **Problem:** The existing routes live under `/api/v1/admin/knowledge/...` (`apps/knowledge/urls.py:12-19`, `test_knowledge_admin.py:12`, `test_masterplan_urls.py:25`). The plan uses `/api/v1/knowledge/...`.
* **Fix:** Use `/api/v1/admin/knowledge/articles` and `/articles/<uuid:public_id>`, and refer to the existing `/api/v1/admin/knowledge/search`.

### B6. There is no way to create the new section-chunked Davidson version - Blocker
* **Lens:** codebase-details, structural, comprehension, impl-readiness
* **Scope:** Tasks 4 and 5
* **Problem:** `store_upload` rejects a duplicate sha256 (`ingest.py:58-59`; the column is unique at `models.py:30`; tested at `test_knowledge_rag.py:62-67`). `_extract_chunks` runs only when the document has no chunks (`ingest.py:153`). `ingest_knowledge` has no `--chunking` option, and `store_upload` has no `chunking` parameter. Re-ingesting the same PDF fails with "already uploaded".
* **Fix:** Add `reingest_knowledge --from <doc_id> --chunking section`. It creates a new unapproved document that copies `title`, `version` and `storage_key`, sets `sha256=NULL`, links to the old document through `supersedes`, and queues ingestion. Add `chunking` to `store_upload` and `DocumentCreateSerializer`. Add `test_section_ingest_creates_new_unapproved_version`.

## Majors

### M1. Task order: Tasks 2 and 3 use `KnowledgeChunk.section`, which Task 4 creates - Major (blocker if tasks are run strictly in order)
* **Lens:** structural
* **Scope:** Task 2 (result shape, citation format), Task 3 (`test_search_returns_kind_and_section`), Task 4 (field)
* **Fix:** Move `section`, `chunking` and `eval_hit_at_3`, with their migrations, into Task 1 or a new Task 0. Add a "Task order and dependencies" list (1 → 2 → 3, 4 → 5, 2+3+5 → 6). Move `test_stale_embedding_not_searched` and the FTS-without-embedding check from Task 1 to Task 2, and update the pointers in Review Focus 1-2.

### M2. The full-text gate drops articles that have no embedding when the query embedder works - Major
* **Lens:** codebase-details, design
* **Scope:** Task 2, Review Focus 2, `test_embed_failure_keeps_fts`
* **Problem:** `search.py:61` skips a full-text hit that failed the similarity bar whenever a query vector exists. An article saved during an outage (`embedding IS NULL`) is invisible once the service recovers.
* **Fix:** Exempt articles with a null embedding, a mismatched model, or `embedded_hash != content_hash`. This mirrors the existing exemption for documents embedded with another model. Write the test with the query embedder working.

### M3. Search consumers other than `references_block` assume chunk fields - Major
* **Lens:** codebase-details
* **Scope:** Task 2 (Files list)
* **Problem:**
  * `dialogue.py:117` and `dialogue.py:211-213`, and `report_analysis.py:26` and `:525`, read `p["page_number"]`.
  * `turn.passage_ids` stores chunk pks (`test_knowledge_rag.py:183`).
  * `_alnum` in `dialogue.py:104` keeps only `[a-z0-9]`, so quotes from a Bangla article can never be grounded.
* **Fix:**
  * Add `dialogue.py` and `report_analysis.py` to Task 2.
  * Report and lab-report analysis should call search with `include_articles=False`.
  * Store passage ids as kind-prefixed strings, or add a separate `article_ids` field (with a migration).
  * Make the grounding check Unicode-aware.
  * Add a test for each change.

### M4. Versioning and approve/retire depend on behaviour the code doesn't have - Major
* **Lens:** codebase-details, design, impl-readiness, comprehension
* **Scope:** Task 5, approve rule
* **Problem:**
  * Matching versions by `title` is fragile and ambiguous: `make_doc` defaults to "Fever Guide", and an admin can rename a document.
  * The approve view is not wrapped in a transaction (`views.py:118-121`). Retire is a separate view (`views.py:125-134`).
  * Two approvals running at the same time could each treat the other as the old version.
  * The CLI path `ingest_knowledge --approve` (`ingest_knowledge.py:37-41`) bypasses the gate and the retire step.
  * If retire only sets `retired_at`, `_scope()` must also exclude retired documents.
* **Fix:**
  * Add a `supersedes` FK.
  * Approve inside `transaction.atomic()` with `select_for_update` on both rows, reusing the logic from `KnowledgeDocumentRetireView`, and write a "retired (superseded by X)" audit event.
  * Make sure `_scope` filters out retired documents.
  * Route the CLI approve through the same service.
  * List the existing approve tests (`test_knowledge_admin.py:78-89`) as regression checks.

### M5. Null scores make the eval gate undefined - Major
* **Lens:** all lenses that looked at Task 5
* **Scope:** Task 5
* **Problem:** Every existing document has `eval_hit_at_3 = NULL`, and `new < None` raises `TypeError`. The plan doesn't say how `force` is passed or what the 409 body looks like.
* **Fix:**
  * If the new score is null, return 409 "eval not run".
  * If the old score is null, require `force`, or evaluate the old version in the same run.
  * Add `force = BooleanField(default=False)` to `ApproveSerializer`.
  * 409 body: `{"detail", "new", "old", "regressed_cases"}`.

### M6. The eval gate measures the wrong thing and is too noisy - Major
* **Lens:** design, zoom-out, inventive-catalyst, codebase-details
* **Scope:** Task 5 (`hit_at_3`, `kb_eval.jsonl`)
* **Problem:**
  * Section chunks get their page from an estimate, so `expect_page_range` is biased against the version being judged.
  * Term matching rewards long chunks.
  * With 30 cases, one case is about 3.3 points, so a strict `new < old` comparison is noise.
  * A stored old score may come from a different embedding model.
  * The gold file can be edited until a worse version passes.
  * The fixture is "written by the team": no owner, no step, no edition.
  * Whether article results count is undefined.
* **Fix:**
  * Score old and new in one run with the current model.
  * Hit rule: page range ±1 AND at least one term, or a text anchor.
  * Gate on `new >= old - 1 case`, and report the score per language.
  * Store the gold-file hash and the model next to the score.
  * Use `include_articles=False`.
  * Make writing the fixture an explicit step (60 or more cases, with the source edition named, including about 10 questions that should return nothing), or ship a 6-case seed.
* **Simpler alternative (zoom-out):** keep `eval_knowledge` as a report only, approve by hand, and drop the 409/force path and the UI Force button.

### M7. pypdf font-size heading detection is fragile as specified - Major
* **Lens:** all lenses
* **Scope:** Task 4 (`split_sections`)
* **Problem:**
  * `visitor_text(text, cm, tm, font_dict, font_size)` fires per text fragment, not per line. `font_size` is often the raw `Tf` operand (1.0), with the real size carried in the matrices.
  * Running heads, captions and drug boxes use large fonts too.
  * The "fewer than 1 heading per 10 pages" check cannot catch a page full of fake headings, and its rounding is not defined.
  * The page offset "estimated from character position" can't be implemented as written.
* **Fix:**
  1. Use `PdfReader.outline` (the PDF bookmarks) first.
  2. Fall back to font sizes only when there is no outline. Effective size = `font_size * sqrt(tm[2]^2 + tm[3]^2) * cm scale`, rounded to 0.5 pt. Group fragments into lines by y-position. Drop lines that repeat on more than 30% of pages.
  3. Fallback rule: `headings < page_count / 10`. After a fallback, set `chunking = "page"`.
  4. Map offsets to pages with a list of page start offsets and `bisect`.
  5. Before committing, run a spike on the real Davidson PDF that records the heading count and a preview of the first 50 section paths.
  6. Put the work in the Celery task and state the expected runtime.

### M8. reportlab is not installed, so the section tests would be silently skipped - Major
* **Lens:** codebase-details, impl-readiness, comprehension
* **Scope:** Task 4 fixture
* **Problem:** `pyproject.toml` has no reportlab (`pypdf>=5.0.0` at line 20). "Skip if not installed" means Step 2 passes while nothing is tested.
* **Fix:** Extend `tests/kb.py::make_pdf`, which already writes raw `Tf` operators (`kb.py:28`), to accept per-line `(text, size)` pairs. Add a fixture that uses `1 Tf` with `Tm` scaling and a header repeated on every page.

### M9. The embedding prefix is in the wrong place, and section is missing from FTS - Major
* **Lens:** impl-readiness, codebase-details
* **Scope:** Task 4
* **Problem:** Embedding happens in the `ingest_document` resume loop (`ingest.py:163`), not in `_extract_chunks`. `_fill_search_vectors` (`ingest.py:92-99`) ignores the section. A crash during the batched saves (`ingest.py:123-126`) leaves partial chunks, and resume then skips extraction.
* **Fix:**
  * Prefix `f"{doc.title} › {c.section}\n"` at `ingest.py:163`.
  * Add the section to `search_vector` with weight A.
  * Truncate `section` to 255 characters.
  * Extract inside one transaction, or delete partial chunks on retry.

### M10. `kb_version()` ignores articles, and hard delete loses evidence - Major
* **Lens:** codebase-details, zoom-out, impl-readiness, inventive-catalyst
* **Scope:** Tasks 1-3, `versioning.py:9-11`
* **Problem:** Triage sessions record `kb_version` (`services.py:181`). Edits to articles never change it, and a hard delete destroys the text that past calls cited (D13).
* **Fix:** Include each enabled article's `(public_id, content_hash)` in the hash, and update the expectations at `test_knowledge_rag.py:156-172`. Use a soft delete (`deleted_at`), or snapshot the title and answer in the audit event.

### M11. The treatment-advice check reuses a validator that doesn't fit articles - Major
* **Lens:** codebase-details, design, comprehension, impl-readiness
* **Scope:** Global Constraints, Task 1
* **Problem:** `validate_assistant_output` (`policy.py:54-59`) returns `(text, "declined")`. It does not expose a list. It contains 8 English drug names, and its `<number> ml/tablet` pattern would block legitimate articles such as "500 ml পানি পান করুন". Bangla drug spellings (প্যারাসিটামল) and doses written with Bangla digits get through.
* **Fix:** Write a separate `validate_article_text` with Bangla drug names and dose patterns, with its own tests, and a defined 400 body. Either drop the `emergency` category or require a reviewer name for it.

### M12. Articles conflict with spec §4/D5 (live doctor fees and times) - Major
* **Lens:** structural
* **Scope:** Goal; the `appointments` and `billing` categories
* **Problem:** Admin articles about fees or hours can contradict the doctor data that Plan A owns, and the agent must never invent fees or times.
* **Fix:** Add a Global Constraint: articles cover only general and hospital-level facts, and doctor fees and schedules come only from the Doctors data. Add helper text in the UI. Optionally reject articles that name a doctor.

## Minors

1. **Article migration (Task 1):** copy the HNSW index from 0002 (`m=16`, `ef_construction=64`, `vector_cosine_ops`) and add a GIN index on `search_vector`. Enumerate migrations 0004-0006, which depend on `0003_embedding_1024`, in each Files list.
2. **Model change (Task 1):** changing the embedding model hides every article from vector search. Add a `reembed_articles` command.
3. **Article fields (Task 1):** `public_id = UUIDField(default=uuid4, unique=True)`. Generalise `_audit` so it can write `object_type="knowledge_article"`.
4. **Prompt budget (Global Constraints):** 3 × 800 characters is about 2.7 times the current budget and has a cost in voice latency. Justify it or measure it, or use 3 × 600. Include short articles whole, and trim only book passages. Say where `REFERENCE_PASSAGES` and `REFERENCE_CHARS` live, and note that `references_block` (`context.py:27`) currently takes `passages[:2]`.
5. **Result mapping (Task 2):** add a per-kind table for `id`, `document_name`, `section`, `page` and `title`, and the language filter (is an `en` article offered to a Bangla caller?).
6. **Keyword noise (Review Focus 3):** weak keyword hits on common Bangla words make `test_unrelated_query_returns_none` flaky. Add a minimum `ts_rank` per source and a stopword list.
7. **Task 3 API details:** toggle via PATCH, pagination and ordering, error shapes, `force` sent in the body, the exact OpenAPI regeneration command, and tests `test_delete_audited` and `test_list_filters`. The admin list should show embedding status (pending/failed/stale).
8. **Task 2 Step 1:** remove `test_existing_callers_unchanged`, which is really a command, not a test.
9. **Task 4 Files block:** "Create" appears twice. Merge the entries.
10. **Task 6:** add a test entry, or state that the UI is checked by hand. Say whether the test box sends `include_unapproved`.
11. **Length limits (Task 1):** say whether the 120 and 1200 limits count code points or grapheme clusters, and use the same measure in the UI counter.
12. **Plan structure:** add a `## Tasks` H2, define Davidson, platform admin and audit event, summarise D5 and D6, add an out-of-scope/rollback section, and move pixel-level UI and threshold details out of the plan.

## Existing tests at risk

- `tests/test_knowledge_admin.py:119-124` (B4)
- `tests/test_knowledge_admin.py:78-89`, and the other approve tests (M4, M5)
- `tests/test_knowledge_rag.py:62-67`, the duplicate-sha upload test (B6, if the re-ingest path is changed carelessly)
- `tests/test_knowledge_rag.py:156-172`, `kb_version` (M10)
- `tests/test_knowledge_rag.py:183`, `passage_ids` (M3)
- `tests/test_triage_knowledge_context.py:48` should survive if the chunk citation format is unchanged.
