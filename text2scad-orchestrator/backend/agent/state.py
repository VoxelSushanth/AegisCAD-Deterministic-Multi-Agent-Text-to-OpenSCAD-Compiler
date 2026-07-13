"""
LangGraph State Definition.
TypedDict schema for tracking workflow state across agent nodes.
"""

from typing import TypedDict, List, Optional, Annotated
from typing_extensions import NotRequired


def append_error(errors: List[str], new_error: str) -> List[str]:
    """Reducer function to append errors to the state."""
    return errors + [new_error] if new_error else errors


class AgentState(TypedDict):
    """
    Complete state representation for the Text2SCAD orchestration graph.
    
    Attributes:
        prompt: The original user input describing the 3D model
        entities: Extracted dimensional and geometric constraints
        scad_code: Generated OpenSCAD source code
        errors: Accumulated list of compilation errors across retries
        stl_path: Path to the successfully generated STL file
        retries: Number of validation retry attempts
        current_step: Current execution step for frontend visualization
        is_complete: Whether the workflow has completed successfully
    """
    prompt: str
    entities: dict
    scad_code: str
    errors: Annotated[List[str], append_error]
    stl_path: Optional[str]
    retries: int
    current_step: str
    is_complete: bool
