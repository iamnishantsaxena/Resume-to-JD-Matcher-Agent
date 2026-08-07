"""
Utility functions for JSON parsing and validation against Pydantic models.

Provides a centralized pipeline for validating LLM responses against
structured schema definitions.
"""

import json
import logging
from typing import Type, TypeVar, Dict, Any

from pydantic import BaseModel, ValidationError

logger = logging.getLogger(__name__)

T = TypeVar('T', bound=BaseModel)


def parse_and_validate(response: str, model: Type[T]) -> T:
    """
    Parse LLM JSON response and validate against Pydantic model.
    
    Args:
        response: Raw JSON string from LLM
        model: Pydantic model class to validate against
        
    Returns:
        Validated instance of the model
        
    Raises:
        ValueError: If JSON is invalid or validation fails
    """
    try:
        # Parse JSON
        data = json.loads(response)
        logger.debug(f"Successfully parsed JSON response")
        
        # Validate against Pydantic model
        validated_obj = model.model_validate(data)
        logger.debug(f"Successfully validated against {model.__name__}")
        return validated_obj
        
    except json.JSONDecodeError as e:
        error_msg = f"Invalid JSON from LLM: {str(e)}\nResponse preview: {response[:500]}"
        logger.error(error_msg)
        raise ValueError(error_msg) from e
        
    except ValidationError as e:
        error_msg = f"Pydantic validation failed for {model.__name__}:\n{str(e)}"
        logger.error(error_msg)
        raise ValueError(error_msg) from e


def get_model_json_schema(model: Type[BaseModel]) -> Dict[str, Any]:
    """
    Get JSON schema for a Pydantic model for use with LLM response_format.
    
    Args:
        model: Pydantic model class
        
    Returns:
        JSON schema as dictionary
    """
    schema = model.model_json_schema()
    logger.debug(f"Generated JSON schema for {model.__name__}")
    return schema


def format_model_schema_for_prompt(model: Type[BaseModel]) -> str:
    """
    Format Pydantic model schema as a human-readable string for prompts.
    
    Args:
        model: Pydantic model class
        
    Returns:
        Formatted schema description
    """
    schema = model.model_json_schema()
    return json.dumps(schema, indent=2)