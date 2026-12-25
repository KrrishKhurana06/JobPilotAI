# Resume & Application Module — Deep Audit

**Date:** 2026-12-20 · **Scope:** `backend/app/api/resume.py`, `backend/app/api/applications.py`, resume/application services, `Resumes.tsx`, `Applications.tsx`, `api.ts`
**Method:** Line-by-line inspection of every file in scope. Every finding below cites file + line evidence.

---

## 1. Verdict Summary

| Area | Status |
|---|---|
| Resume upload (PDF/DOCX text extraction) | ✅ Implemented (untested end-to-end; TXT accepted by UI but rejected by backend) |
| Resume parsing (regex-based, structured output) | ⚠️ Implemented but low fidelity + false-positive skill patterns |
| Job description analysis | ⚠️ Implemented but has dead regex patterns; no persistence of analysis |
| Tailored resume engine | ❌ Broken key contract (see CR-2); no persistence; no editing |
| Cover letter engine | ❌ Generates fabricated content (violates factual-integrity rule); not persisted to DB |
| Document export (PDF/DOCX) | ❌ Broken contract: endpoint builds flat content, exporter expects `sections` → empty files; fpdf bullet crash risk |
| Application lifecycle (statuses, approval, confirmation) | ✅ Solid (VALID_TRANSITIONS, approve-gating, 409 duplicates) |
| ready-for-approval resume/cover-letter linkage | ❌ Params accepted then silently ignored (CR-6) |
| Frontend Resumes.tsx | ❌ Undefined function call; profiles[0] selection; edits never persist |
| Frontend Applications.tsx | ❌ Undefined variable in approval flow; uses legacy `profile?.id`; missing icon import |
| Tests | ⚠️ 165 pass but zero coverage on resume generate/analyze/export endpoints |

---

## 2. Critical Findings (will break at runtime)

### CR-1 — `analyze-job` calls `calculate_match_score` with wrong arity → TypeError
`backend/app/api/resume.py:233`
```python
match_result = calculate_match_score(resume_skills, job_analysis.get('required_skills', []))
```
Signature (`tailored_resume.py:123`) is `calculate_match_score(resume_skills, job_required_skills, job_preferred_skills)` — 3 required positional args. **Every POST to `/resumes/{id}/analyze-job/{jid}` raises `TypeError` → 500.**

### CR-2 — Tailored resume generator reads non-existent `skills` key
`backend/app/api/resume.py:287` passes `job_analysis` (keys: `required_skills`, `preferred_skills`, …) to `TailoredResumeGenerator`, which reads `job_requirements.get("skills", [])` (`tailored_resume.py:24`). Key mismatch → `target_skills` always empty → no prioritization ever happens, `relevance_score` = 0, output silently equals input order. **Silent logic failure, no exception.**

### CR-3 — Export endpoint builds content the exporter cannot render
`backend/app/api/resume.py:328-335` builds `{contact, skills, experience, education, projects, certifications}`; `DocumentExporter.export_docx`/`export_pdf` (`document_exporter.py:60,185`) render only `content.get('sections', [])`. **Result: valid 200 response, but the exported PDF/DOCX contains only a title line — no name, skills, experience.** Files exist, appear "successful", are useless.

### CR-4 — fpdf bullet character crashes PDF list rendering
`document_exporter.py:198` `pdf.cell(10, 6, f'• {item}')` with core font Helvetica (latin-1 only). `•` (U+2022) is not representable → `FPDFUnicodeEncodingException` the moment a `sections`-based PDF with a list is produced. Currently masked by CR-3. Must switch to ASCII `-`/latin-1-safe bullet or set an embedded Unicode font.

### CR-5 — Cover letter generator fabricates candidate facts
`cover_letter.py:144-163` fills template with invented claims: `"key_achievement": "solved complex problems through innovative approaches"`, `experience_company_1` = `current_company or "a leading tech company"`, canned `requirement_1..3`, `skill_description_1..3`, `company_mission`, `experience_title_2: "Technical Professional"`, etc. This directly violates the project rule *never invent experience/skills/employers*. Cover letters must contain only extracted profile data + clearly-marked `[PLACEHOLDER: …]` markers for anything the user must fill in.

### CR-6 — `ready-for-approval` drops resume/cover-letter linkage
`backend/app/api/applications.py:512-541` accepts `resume_id`/`cover_letter_id` query params and **never stores them** (they are not referenced in the function body). `Applications.tsx:122` passes them. The `GeneratedResume`/`CoverLetter` tables (unique `application_id`) are **never written by any code path** — cover letters are returned inline only, `cover_letter_id` returned to the frontend is the fake string `f"{resume_id}_{job_id}"` (`resume.py:406`).

### CR-7 — `calculate_match_score` operator-precedence bug
`tailored_resume.py:156-157`:
```python
"matched_skills": list(resume_set & required_set | preferred_set),
"missing_skills": list((required_set - resume_set) | (preferred_set - resume_set)),
```
`&` binds tighter than `|`, so `matched_skills` = `(resume∩required) ∪ preferred` — includes **preferred skills the user does not have**. `missing_skills` wrongly includes all missing preferred too (arguable) but matched list is wrong. Also `matched_skills` is a set union of lowercase strings, not normalized to resume casing.

### CR-8 — `/api/v1/applications/stats` mislabels counts
`backend/app/api/applications.py:193-197`: `stats["ready_for_approval"]` is computed as `submitted + under_review + interview + offer`. Field name vs. semantics mismatch → Dashboard/cards show wrong numbers.

### CR-9 — Resumes.tsx calls an undefined function
`frontend/src/pages/Resumes.tsx:121`: `const result = await uploadResume(formData);` — no `uploadResume` symbol exists in scope (the API method is `apiService.uploadResume`). Upload button throws `ReferenceError` → caught, reports "Upload failed". **Upload can never succeed from the UI.**

### CR-10 — Resumes.tsx violates active-profile rule
`Resumes.tsx:65-83` fetches profiles and does `setProfileId(profiles[0].id)` — the exact "never silently select profiles[0]" violation fixed everywhere else but missed here. Must use `useApi()` → `activeProfileId`.

### CR-11 — Applications.tsx uses legacy `profile?.id`
`Applications.tsx:42`: `const userId = profile?.id;` (legacy first-profile). Same violation; must be `activeProfileId` like Jobs.tsx.

### CR-12 — Applications.tsx references undefined `masterResumes`
`Applications.tsx:136`: `generateCoverLetter(masterResumes?.is_master ? masterResume.id : masterResume.id, …)` — `masterResumes` doesn't exist → `ReferenceError` (caught by the surrounding try/catch, so cover-letter generation in the ready-for-approval flow silently never runs).

### CR-13 — Applications.tsx uses unimported `ExternalLink` icon
`Applications.tsx:362` renders `<ExternalLink/>`; import line 2 omits it → runtime `ReferenceError` when an application with a job URL opens the detail modal.

---

## 3. Implemented & Working (do not recreate)

- **Upload + text extraction** (`resume_service.py`): pypdf for PDF (page count, encrypted flag, empty-text detection), python-docx for DOCX (paragraphs + tables). Files saved under `storage/uploads/{user_id}_{filename}`; graceful `ResumeExtractionResult` error objects; `.txt` deliberately unsupported (test asserts this).
- **Upload endpoint** (`resume.py:17-86`): content-type whitelist (PDF/DOCX only), 400 on missing `user_id`, 422 on extraction failure, best-effort parse persisted to `parsed_structured_data` (parse failure does not fail upload — intentional).
- **Parser** (`resume_parser.py`): regex extraction of skills/education/experience/projects/certifications/contact; deterministic; pure functions, no I/O.
- **Analyzer** (`job_analyzer.py`): required/preferred skill split via section regex; seniority/years/company-size/remote/benefits detection; returns pydantic-validated dict.
- **Application lifecycle** (`applications.py`): `VALID_TRANSITIONS` enforced in `PUT /{id}/status`; 409 duplicate prevention on (user_id, job_id) at :277-285 and in batch-create (:422-428); `/approve` gated on `ready_for_approval` status; `/confirm-submission` gated on `approved_at`, sets `submission_confirmation=True` + `applied_at`; `set_ready_for_approval` invalidates prior approval (`approved_at=None, submission_confirmation=False`). No auto-submit path exists anywhere. ✔ Compliant with human-in-the-loop rules.
- **Follow-ups**: `POST /{id}/follow-up` (ISO parse with Z→+00:00 handling, `status="pending"`), `GET /{id}/overdue-follow-ups`.
- **Frontend Applications.tsx UI**: status colors, filters/search, checklist, approval status display, manual confirm-submission with `window.confirm`, follow-up creation + overdue modal — structure is good; only the bugs in §2 need fixing.

---

## 4. Partial / Technical Debt

| Item | Detail |
|---|---|
| Skill regex false positives | Parser patterns `\bgo\b` (matches "go" in prose), `\bai\b`, `\bml\b`; analyzer `\br\b` (matches any standalone "r"), `\bc\bc\b` (dead pattern — can never match), `\bpp\.? ??dev\b`, `\bmicro.? ??engine\b` (junk). Wrong-skill matches poison match scores. |
| `GET /resumes/{id}/parse` is a read via GET that does no persistence; `PUT /reparse` persists. Inconsistent but functional. |
| `delete_resume` deletes DB row only; file remains in `storage/uploads`. No user scoping on get/delete (personal MVP — acceptable, note only). |
| `upload` response omits `parsed_structured_data`/`extracted_text` (schema allows it; minor). |
| Parse failure swallowed with bare `except Exception: pass` (`resume.py:76-77`) — no logging. |
| Tailored resume output is never stored; no editing endpoint; export path for tailored docs exists in exporter (`export_tailored_resume`) but is unreachable from the API. |
| `Resumes.tsx` edit mode: `startEditing` initializes only name/email/phone/location/skills; `editData.experience/education/projects/certifications` are passed to sections but never initialized (undefined → edits lost); `saveEdit` only mutates local state — **no backend endpoint exists to persist edited parsed data**. |
| `Resumes.tsx` accepts `.txt` in file input (`handleFileSelect` + accept attr) but backend rejects → guaranteed 422. UI/backend contract mismatch. |
| `Applications.tsx` `nextStatuses` allows selecting any status, including invalid transitions — backend correctly rejects with 400 but UI shows raw error. Minor UX. |
| `/resumes/upload` has no file-size cap; DOC (legacy `.doc`) passes extension check in service but python-docx will fail on real .doc → 422 path handles it. |
| `applications.py` stats mislabel also hides true `ready_for_approval` count entirely (no real count anywhere). |

---

## 5. API Contracts (as-built)

| Endpoint | Method | Status | Notes |
|---|---|---|---|
| `/resumes/upload` | POST (multipart: `upload_file`,`title`,`is_master`,`user_id`) | ✅ | 201, returns id/title/file_type/is_master/version/created_at |
| `/resumes/` | GET (`user_id` optional) | ✅ | list |
| `/resumes/{id}` | GET / DELETE | ✅ | delete leaves file on disk |
| `/resumes/{id}/parse` | GET | ✅ | returns parsed dict, no persistence |
| `/resumes/{id}/reparse` | PUT | ✅ | persists `parsed_structured_data` |
| `/resumes/{id}/set-master` | POST | ✅ | clears other masters for same user, sets is_active |
| `/resumes/{rid}/analyze-job/{jid}` | POST | ❌ CR-1 500 | fix = pass preferred skills arg |
| `/resumes/{rid}/generate-tailored/{jid}` | POST | ⚠️ CR-2 | 200 but meaningless output; nothing persisted |
| `/resumes/{rid}/generate-cover-letter/{jid}` | POST | ⚠️ CR-5 | 200, fabricated content, fake `cover_letter_id`, nothing persisted |
| `/resumes/{rid}/export?format=` | POST | ❌ CR-3/4 | empty files (docx/pdf) |
| `/api/v1/applications` | POST/GET | ✅ | 409 duplicates |
| `/api/v1/applications/stats` | GET | ⚠️ CR-8 | mislabeled count |
| `/{id}/status` | PUT | ✅ | VALID_TRANSITIONS |
| `/{id}/ready-for-approval` | POST | ⚠️ CR-6 | drops resume/cover_letter params |
| `/{id}/approve` | POST | ✅ | gated |
| `/{id}/confirm-submission` | POST | ✅ | gated on approved_at |
| `/{id}/follow-up`, `/{id}/overdue-follow-ups` | POST/GET | ✅ | |
| `/batch-prepare`, `/batch-create` | POST | ✅ | per-job isolation, `already_exists` list |

## 6. Fix Plan (priority order)

1. **CR-1 + CR-7**: fix `analyze-job` call; fix precedence in `calculate_match_score`; make `job_preferred_skills` optional.
2. **CR-2**: pass `{"skills": required+preferred}` (or read both keys in generator) so tailoring works; include `missing_skills` in response.
3. **CR-3 + CR-4**: build proper `sections` content in export endpoint; ASCII bullet for PDF; verify with a real export to temp dir.
4. **CR-5**: rewrite cover-letter context builder — only real extracted data; `[PLACEHOLDER: …]` markers for company_reason/achievement/requirements; no invented employers/achievements.
5. **CR-6**: persist resume/cover-letter linkage: create `GeneratedResume`/`CoverLetter` rows on generate (or store ids on application at ready-for-approval); return real DB ids.
6. **CR-8**: compute `ready_for_approval` from actual status count.
7. **CR-9/10/11/12/13**: frontend fixes — `apiService.uploadResume`, `activeProfileId` in both pages, remove `masterResumes`, import `ExternalLink`, remove `.txt` from accept.
8. Add backend endpoint `PUT /resumes/{id}/parsed-data` to persist user edits from Resumes.tsx; wire `saveEdit`.
9. Tests: upload→parse→analyze→tailor→cover-letter→export happy path on isolated DB (temp dirs per conftest), approval-invariant tests, export file-content assertions (unzip docx / extract pdf text), stats correctness.
