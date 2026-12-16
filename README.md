# JD-Match AI – Resume & Job Description Matching System
A Python multi-agent system (Google ADK + Gemini) that matches resumes to job descriptions, for **job seekers** and **hiring managers**.

## What it does

**Job seeker** — give it your resume and a JD:
- Match rating, strengths and gaps
- JD keywords you have evidence for but don't state
- Rewrites of your existing bullets aimed at the role (it never invents experience)
- Honest gaps, each with a way to address it
- Likely interview questions, plus a cover letter grounded only in your resume

**Hiring manager** — give it a JD and a folder of resumes:
- Ranks the resumes by a deterministic 0–100 score (`scoring.py`), which is stable across runs
- Adds the LLM's rating, strengths, missing must-haves and gap-targeted interview questions per candidate
- Blind by default: names and contact details are removed before matching

Supports PDF, DOCX, TXT and Markdown. Every agent's output is validated against Pydantic models (`schema.py`) via ADK `output_schema`.

## Project Structure

```
Resume_Agent/
├── agent.py            # root_agent orchestrator (both modes)
├── jd_match/           # one-line entry point for `adk web` / `adk run`
├── rank.py             # hiring-manager batch CLI → CSV shortlist
├── scoring.py          # deterministic match score
├── schema.py           # Pydantic models
├── sub/
│   ├── agent.py        # extractor, matcher and tailoring agents
│   ├── prompts.py
│   └── document_extractor_tool.py
├── INSTALLATION.md
├── requirements.txt
└── README.md
```

## Usage

Create `.env` in the repo root:

```bash
GOOGLE_API_KEY=your_actual_api_key_here
GOOGLE_GENAI_USE_VERTEXAI=FALSE
```

**Chat UI (both modes)**, run from the repo root:

```bash
adk web          # open the URL it prints, choose "jd_match", upload a resume + JD
adk run jd_match # same agent, in the terminal
```

Say what you want: "tailor my resume for this role" (job seeker) or "rank these candidates" (hiring manager).

**Batch ranking (hiring manager):**

```bash
python3 rank.py job.pdf resumes/ -o shortlist.csv            # blind (default)
python3 rank.py job.pdf resumes/ -o shortlist.csv --no-blind # keep names
```

**Self-checks (no API key needed):**

```bash
python3 schema.py && python3 scoring.py
```

Model IDs are set in `sub/agent.py` (workers) and `agent.py` (root).

## Support

- GitHub: https://github.com/iamnishantsaxena/JD-Match-AI
