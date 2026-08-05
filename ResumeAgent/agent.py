"""
Root agent for orchestrating resume and job description processing pipeline.

This module coordinates multiple specialized sub-agents:
- JD Extractor: Extracts and structures job description data
- Resume Extractor: Extracts and structures resume data  
- Matcher: Compares resume against job description

All responses are validated against Pydantic models defined in schema.py.
"""

import logging
from typing import Optional, Union

from google.adk.agents import Agent
from google.adk.tools.agent_tool import AgentTool

from ResumeAgent.sub.agent import (
    jd_extractor_agent,
    resume_extractor_agent,
    resume_jd_matcher_agent
)
from ResumeAgent.sub.prompts import root_agent_prompt
from ResumeAgent.schema import JobDescription, CandidateResume, MatchSummaryData
from ResumeAgent.utils import parse_and_validate

logger = logging.getLogger(__name__)


def validate_agent_response(response: str, expected_model) -> Union[JobDescription, CandidateResume, MatchSummaryData]:
    """
    Validate agent response against expected Pydantic model.
    
    Args:
        response: Raw JSON response from agent
        expected_model: Pydantic model class to validate against
        
    Returns:
        Validated model instance
        
    Raises:
        ValueError: If validation fails
    """
    try:
        validated = parse_and_validate(response, expected_model)
        logger.info(f"Successfully validated response against {expected_model.__name__}")
        return validated
    except ValueError as e:
        logger.error(f"Response validation failed: {e}")
        raise


root_agent = Agent(
    name="root_agent",
    description=(
      "Root agent that coordinates multiple sub-agents for job description and resume processing. "
      "It can extract job descriptions, extract resumes, and automatically performs matching and summarization when both documents are available."
    ),
    model="gemini-2.5-pro",
    instruction=root_agent_prompt,
    tools=[
        AgentTool(agent=jd_extractor_agent),
        AgentTool(agent=resume_extractor_agent),
        AgentTool(agent=resume_jd_matcher_agent)
    ],
    output_key="match_result",
)

# Store response models for validation
root_agent._response_schema_references = {
    "jd_extractor_agent": JobDescription,
    "resume_extractor_agent": CandidateResume,
    "resume_jd_matcher_agent": MatchSummaryData,
}

agent = root_agent