"""
Root agent: orchestrates extraction, matching and (for job seekers) tailoring.

Sub-agents validate their own output via ADK `output_schema` (see sub/agent.py).
Run interactively with `adk web` / `adk run`; batch-rank resumes with rank.py.
"""

from google.adk.agents import Agent
from google.adk.tools.agent_tool import AgentTool

from jd_match.workers import (
    jd_extractor_agent,
    resume_extractor_agent,
    resume_jd_matcher_agent,
    tailoring_agent,
)
from jd_match.documents import DocumentExtractorTool
from jd_match.prompts import root_agent_prompt


def extract_document_text(file_path: str) -> str:
    """Extract plain text from a local PDF, DOCX, TXT or MD file.

    Args:
        file_path: Path to the document on the local machine.

    Returns:
        The document's text, or an error message starting with "Error".
    """
    return DocumentExtractorTool()(file_path)


root_agent = Agent(
    name="root_agent",
    description=(
        "Coordinates resume / job-description analysis: extraction, matching, resume "
        "tailoring for job seekers, and blind candidate ranking for hiring managers."
    ),
    model="gemini-2.5-pro",
    instruction=root_agent_prompt,
    tools=[
        extract_document_text,
        AgentTool(agent=jd_extractor_agent),
        AgentTool(agent=resume_extractor_agent),
        AgentTool(agent=resume_jd_matcher_agent),
        AgentTool(agent=tailoring_agent),
    ],
)

agent = root_agent
