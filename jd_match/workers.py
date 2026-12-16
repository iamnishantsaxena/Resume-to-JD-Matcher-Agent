"""Worker agents. Each one returns JSON that ADK validates against its `output_schema`.

ADK forbids tools on an agent with `output_schema`, so document -> text extraction
happens before these agents run (root agent's DocumentExtractorTool, or rank.py).
"""

from google.adk.agents import Agent

from .prompts import (
    jd_entity_extraction_prompt,
    resume_extractor_prompt,
    resume_jd_matcher_prompt,
    tailoring_prompt,
)
from jd_match.schema import CandidateResume, JobDescription, MatchResult, TailoringAdvice

# output_schema agents can't transfer control; saying so explicitly silences ADK's warning.
COMMON = dict(model="gemini-2.5-flash", disallow_transfer_to_parent=True, disallow_transfer_to_peers=True)

jd_extractor_agent = Agent(
    name="jd_extractor_agent",
    description="Extracts and structures job description information from raw JD text.",
    instruction=jd_entity_extraction_prompt,
    output_schema=JobDescription,
)

resume_extractor_agent = Agent(
    name="resume_extractor_agent",
    description="Extracts and structures resume information from raw resume text.",
    instruction=resume_extractor_prompt,
    output_schema=CandidateResume,
)

resume_jd_matcher_agent = Agent(
    name="resume_jd_matcher_agent",
    description=(
        "Compares a structured JD JSON against a structured resume JSON and returns a "
        "full match analysis with strengths, gaps and interview questions."
    ),
    instruction=resume_jd_matcher_prompt,
    output_schema=MatchResult,
)

tailoring_agent = Agent(
    name="tailoring_agent",
    description=(
        "For a job seeker: given the JD JSON, resume JSON and match result, suggests keyword "
        "additions, grounded bullet rewrites, honest gaps and a cover letter."
    ),
    instruction=tailoring_prompt,
    output_schema=TailoringAdvice,
)
