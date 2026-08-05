import logging
from typing import Optional, Type

from google.adk.agents import Agent
from pydantic import BaseModel

from .prompts import (
    jd_entity_extraction_prompt,
    resume_extractor_prompt,
    resume_jd_matcher_prompt,
)
from .document_extractor_tool import DocumentExtractorTool
from ResumeAgent.schema import JobDescription, CandidateResume, MatchSummaryData
from ResumeAgent.utils import get_model_json_schema

logger = logging.getLogger(__name__)


def create_extraction_agent(
    name: str,
    description: str,
    instruction: str,
    model: str = "gemini-2.5-flash",
    tool: Optional[DocumentExtractorTool] = None,
    response_model: Optional[Type[BaseModel]] = None,
) -> Agent:
    """
    Create an extraction agent with optional Pydantic model validation.
    
    Args:
        name: Agent name
        description: Agent description
        instruction: System prompt/instruction
        model: Model to use (default: gemini-2.5-flash)
        tool: Optional DocumentExtractorTool
        response_model: Optional Pydantic model for response validation
        
    Returns:
        Configured Agent instance
    """
    tools = [tool] if tool else []
    
    agent = Agent(
        name=name,
        description=description,
        model=model,
        instruction=instruction,
        tools=tools
    )
    
    # Add JSON schema for structured output if model provided
    if response_model:
        try:
            schema = get_model_json_schema(response_model)
            # Store schema in agent for reference during validation
            agent._response_schema = schema
            agent._response_model = response_model
            logger.debug(f"Added response schema for {response_model.__name__} to agent {name}")
        except Exception as e:
            logger.warning(f"Failed to add response schema to agent {name}: {e}")
    
    return agent


# Define the agents for resume and job description extraction, and matching
resume_extractor_agent = create_extraction_agent(
    name="resume_extractor_agent",
    description="The agent that extracts and structures resume information from text",
    instruction=resume_extractor_prompt,
    tool=DocumentExtractorTool(),
    response_model=CandidateResume  # ← Enforce response schema
)

jd_extractor_agent = create_extraction_agent(
    name="jd_extractor_agent",
    description="The agent that extracts and structures job description information from text",
    instruction=jd_entity_extraction_prompt,
    response_model=JobDescription  # ← Enforce response schema
)

resume_jd_matcher_agent = Agent(
    name="resume_jd_matcher_agent",
    description=(
        "The agent that summarises the match result between the job description and the resume. "
        "It takes the match result as input and provides a summary of the match."
    ),
    model="gemini-2.5-flash",
    instruction=resume_jd_matcher_prompt,
    output_key="match_result"
)
# Store response model for matcher agent as well
resume_jd_matcher_agent._response_model = MatchSummaryData
resume_jd_matcher_agent._response_schema = get_model_json_schema(MatchSummaryData)
