"""Hiring-manager batch mode: rank a folder of resumes against one JD.

    python3 rank.py jd.pdf resumes/ -o shortlist.csv [--no-blind]

Sorted by the deterministic score (scoring.py); the LLM match adds the rating,
strengths, missing must-haves and interview questions.
"""

import argparse
import asyncio
import csv
import sys
from pathlib import Path

from dotenv import load_dotenv
from google.adk.runners import InMemoryRunner
from google.genai import types

from jd_match.schema import CandidateResume, JobDescription, MatchResult
from jd_match.scoring import score
from jd_match.workers import jd_extractor_agent, resume_extractor_agent, resume_jd_matcher_agent
from jd_match.documents import DocumentExtractorTool

SUPPORTED = {".pdf", ".docx", ".txt", ".md"}


async def ask(runner: InMemoryRunner, text: str, model):
    """Send one message to a single-agent runner and validate its final JSON reply."""
    session = await runner.session_service.create_session(app_name=runner.app_name, user_id="rank")
    reply = ""
    async for event in runner.run_async(
        user_id="rank",
        session_id=session.id,
        new_message=types.Content(role="user", parts=[types.Part(text=text)]),
    ):
        if event.is_final_response() and event.content and event.content.parts:
            reply = "".join(p.text or "" for p in event.content.parts)
    return model.model_validate_json(reply)


def blind(cv: CandidateResume, label: str) -> CandidateResume:
    """Strip identity before matching; keep location/work rights, which are job criteria."""
    profile = cv.Candidate_Profile.model_copy(
        update={"Name": label, "Email": "", "Phone": "", "LinkedIn_URL": None, "Portfolio_URL": None}
    )
    return cv.model_copy(update={"Candidate_Profile": profile})


async def main(jd_path: Path, resume_dir: Path, out: Path, blind_mode: bool):
    jd_runner = InMemoryRunner(jd_extractor_agent, app_name="rank_jd")
    cv_runner = InMemoryRunner(resume_extractor_agent, app_name="rank_cv")
    match_runner = InMemoryRunner(resume_jd_matcher_agent, app_name="rank_match")

    jd = await ask(jd_runner, DocumentExtractorTool.extract_text(str(jd_path)), JobDescription)
    print(f"JD: {jd.jobTitle}", file=sys.stderr)

    files = sorted(p for p in resume_dir.iterdir() if p.suffix.lower() in SUPPORTED)
    rows = []
    # ponytail: sequential; asyncio.gather with a semaphore if batches get large
    for i, path in enumerate(files, 1):
        print(f"[{i}/{len(files)}] {path.name}", file=sys.stderr)
        try:
            cv = await ask(cv_runner, DocumentExtractorTool.extract_text(str(path)), CandidateResume)
            if blind_mode:
                cv = blind(cv, f"Candidate {i}")
            pair = (
                f"Job Description JSON:\n{jd.model_dump_json(by_alias=True)}\n\n"
                f"Candidate Resume JSON:\n{cv.model_dump_json(by_alias=True)}"
            )
            match = await ask(match_runner, pair, MatchResult)
            s = score(jd, cv)
            rows.append({
                "file": path.name,
                "candidate": cv.Candidate_Profile.Name,
                "score": s["score"],
                "overall_rating": match.matchSummary.overallRating,
                "years_experience": s["years_experience"],
                "missing_must_haves": "; ".join(s["missing_must_haves"]),
                "key_strengths": "; ".join(match.matchSummary.keyStrengths),
                "key_weaknesses": "; ".join(match.matchSummary.keyWeaknesses),
                "interview_questions": " | ".join(match.interviewQuestions),
                "error": "",
            })
        except Exception as e:  # one bad resume shouldn't sink the batch
            rows.append({"file": path.name, "score": -1, "error": f"{type(e).__name__}: {e}"})
            print(f"  failed: {e}", file=sys.stderr)

    rows.sort(key=lambda r: r["score"], reverse=True)
    fields = ["file", "candidate", "score", "overall_rating", "years_experience", "missing_must_haves",
              "key_strengths", "key_weaknesses", "interview_questions", "error"]
    with out.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields, restval="")
        w.writeheader()
        w.writerows(rows)
    print(f"Wrote {len(rows)} rows to {out}", file=sys.stderr)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("jd", type=Path, help="Job description file (pdf/docx/txt/md)")
    ap.add_argument("resumes", type=Path, help="Folder of resumes")
    ap.add_argument("-o", "--out", type=Path, default=Path("shortlist.csv"))
    ap.add_argument("--no-blind", action="store_true", help="Keep candidate names/contact details")
    args = ap.parse_args()
    if not args.jd.is_file() or not args.resumes.is_dir():
        ap.error("jd must be a file and resumes must be a folder")
    load_dotenv()
    asyncio.run(main(args.jd, args.resumes, args.out, not args.no_blind))
