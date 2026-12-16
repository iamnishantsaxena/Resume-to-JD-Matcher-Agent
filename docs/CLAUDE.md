# JD-Match AI (Resume_Agent)

Python multi-agent system on Google ADK + Gemini. Extracts structured data from a resume and a job description, then scores how well they match. See [README.md](README.md) for the user-facing overview and [INSTALLATION.md](INSTALLATION.md) for setup.

## Architecture

Modules live at the repo root (no top-level package wrapper) — run everything from the repo root so `sub`, `schema`, `scoring` resolve as top-level imports.

- [agent.py](agent.py) — `root_agent` (orchestrator). Tools: `extract_document_text` (plain function wrapping `DocumentExtractorTool`) + the four sub-agents as `AgentTool`s. Prompt has two modes: job seeker (match + tailor) and hiring manager (blind match per resume, ranked table).
- [jd_match/__init__.py](jd_match/__init__.py) — one-line shim re-exporting `root_agent`, because `adk web` only lists *folders* as apps. `adk web` / `adk run jd_match` from the repo root.
- [sub/agent.py](sub/agent.py) — worker agents, each with ADK `output_schema` (ADK validates their JSON):
  - `jd_extractor_agent` → `JobDescription`
  - `resume_extractor_agent` → `CandidateResume`
  - `resume_jd_matcher_agent` → `MatchResult` (full detailed comparison + `interviewQuestions`)
  - `tailoring_agent` → `TailoringAdvice` (job seeker: keywords, grounded bullet rewrites, gaps, cover letter)
- [sub/prompts.py](sub/prompts.py) — system prompts. Field names are NOT listed in prompts any more; `output_schema` carries the structure.
- [sub/document_extractor_tool.py](sub/document_extractor_tool.py) — text extraction from PDF/DOCX/TXT/MD + keyword classifier.
- [schema.py](schema.py) — all Pydantic models. `_Base` sets `populate_by_name=True` so both alias (`"Candidate Profile"`) and field-name (`Candidate_Profile`, what ADK's `model_dump` emits) spellings validate. `EXAMPLE_JD`/`EXAMPLE_CV` fixtures at module level; `__main__` self-test.
- [scoring.py](scoring.py) — deterministic 0-100 score (must-have 60 / nice-to-have 15 / experience 25; unvalidated skill = half credit; overlapping roles merged). `__main__` assert self-check.
- [rank.py](rank.py) — hiring-manager batch CLI: JD + folder of resumes → CSV sorted by score. Runs each sub-agent via `InMemoryRunner`. Blind by default (`--no-blind` to keep names).

ADK constraints that shaped this: an agent with `output_schema` may not have `tools` (so document text extraction happens in the root agent / rank.py, not the resume extractor), and Gemini response schemas can't express free-form dicts (`additionalProperties`), so `JobDescription.Extra_Details` is `List[str]` of `"Key: value"`.

## Environment

- Local venv at `.venv` (Python 3.12, gitignored). **pip is not installed inside it** — use `uv`: `uv pip install --python .venv/bin/python3 <pkg>`. If `.venv` is missing, recreate: `uv venv --python 3.12 .venv && uv pip install --python .venv/bin/python3 -r requirements.txt`.
- Needs a `.env` with `GOOGLE_API_KEY` and `GOOGLE_GENAI_USE_VERTEXAI=FALSE` to actually call Gemini.
- Offline checks (no API key): `python3 schema.py && python3 scoring.py`, plus the import/wiring smoke test:
  ```bash
  source .venv/bin/activate
  export GOOGLE_GENAI_USE_VERTEXAI=FALSE GOOGLE_API_KEY=dummy
  python3 -c "from agent import agent; print(agent.name, agent.model)"
  ```
- `ignore/` is a local, gitignored scratch folder (interview-prep style notes: ARCHITECTURE.md, CODE_WALKTHROUGH.md, etc.). Not tracked, not verified against current code — treat as possibly stale if ever consulted.

## Recent work (2026-08-07)

Flattened the package: `ResumeAgent/` (the nested package dir) was removed and its contents — `agent.py`, `schema.py`, `utils.py`, `sub/` — moved up to the repo root. The repo folder (`Resume_Agent`) was the only package wrapper needed; the inner `ResumeAgent/` was redundant nesting. All `from ResumeAgent.X import ...` imports in `agent.py` and `sub/agent.py` became bare `from X import ...`; `ResumeAgent/__init__.py` was dropped (root isn't imported as a package — scripts run with the repo root on `sys.path` via `python3 -c` or an interactive shell started there). `sub/__init__.py` (`from . import agent`) is unchanged. README/INSTALLATION import examples and the project-structure tree were updated to match. Verified via the import/wiring smoke test and `schema.py`'s self-test.

## Recent work (2026-08-05)

Finished a rename refactor that had been left mid-flight (`dtypes_common.py`→`schema.py`, `sub/document_extractor.py`→`sub/document_extractor_tool.py`) and fixed the bugs it had introduced:

- **Import bug (package was completely broken):** `sub/agent.py` imported `Agent` from `google.adk.tools.agent_tool` (doesn't exist there) instead of `google.adk.agents`. Confirmed via `ImportError` before the fix, clean import after.
- **Missing dependency:** `requirements.txt` never listed `PyPDF2`, though `document_extractor_tool.py` imports it directly. Added `PyPDF2==3.0.1`; removed `pdfplumber`, `pdfminer.six`, `pypdfium2`, `docx2txt` (unused — not referenced anywhere in the code).
- **Stale model IDs:** `gemini-1.5-pro-latest` → `gemini-2.5-pro` (root); `gemini-2.0-flash-exp` (experimental preview alias) → `gemini-2.5-flash` (all three sub-agents). Also fixed in the INSTALLATION.md troubleshooting tip.
- **Docs synced** with the renamed files: README.md project-structure tree + usage snippet, INSTALLATION.md's "correct import path" note (was still pointing at the deleted `dtypes_common`).
- Removed dead `self.name`/`self.description` attrs on `DocumentExtractorTool.__init__` (unused — see ADK tool-wrapping note above).

All changes verified with `py_compile`, a real import of `ResumeAgent.agent` against the actual installed `google-adk`, `schema.py`'s self-test, and a manual extraction+classification run of `DocumentExtractorTool` against a sample file.

## Known gaps

- No test suite, no CI.
- Never exercised against a live Gemini API call in this session — only import-level wiring and local (non-LLM) extraction were tested. `agent.run(...)` end-to-end behavior is unverified.
- `google-adk` pinned at `1.2.1` in requirements.txt (PyPI latest is much newer, ~2.6.x). Left as-is because it matches what's actually installed and working in `.venv`; a version bump was not attempted.
