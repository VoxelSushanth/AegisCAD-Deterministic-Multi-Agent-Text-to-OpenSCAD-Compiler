"""
LangGraph Node Implementations.
Contains the Extractor, Generator, and Validator node functions for the workflow graph.
"""

import json
from typing import Dict, Any, Literal
from langchain_openai import ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate
from agent.state import AgentState
from agent.schemas import ExtractedEntities
from core.openscad_compiler import get_compiler
from core.config import settings


# Initialize LLM with structured output support
def get_llm():
    """Initialize the LLM client with configuration."""
    return ChatOpenAI(
        model=settings.openai_model,
        temperature=0.1,  # Low temperature for deterministic output
    )


async def extract_node(state: AgentState) -> Dict[str, Any]:
    """
    Extract structured entities from natural language prompt.
    
    This node uses the LLM with structured output to parse the user's
    natural language description into a formal schema containing dimensions,
    features, and constraints.
    
    Args:
        state: Current graph state containing the prompt
        
    Returns:
        Updated state with extracted entities
    """
    prompt = state.get("prompt", "")
    
    if not prompt:
        return {
            "entities": {},
            "current_step": "extraction_failed",
            "errors": ["No prompt provided for extraction"]
        }
    
    llm = get_llm()
    structured_llm = llm.with_structured_output(ExtractedEntities)
    
    extraction_prompt = ChatPromptTemplate.from_messages([
        ("system", """You are an expert 3D modeling assistant that extracts dimensional 
        and geometric information from natural language descriptions.
        
        Your task is to analyze the user's description and extract:
        1. Overall bounding box dimensions [width, depth, height] in millimeters
        2. Individual geometric features (cubes, cylinders, spheres, etc.)
        3. Named dimensional constraints for parametric design
        4. Manufacturing hints if mentioned
        
        Be precise with dimensions. If a dimension is not explicitly stated,
        infer reasonable values based on context and typical use cases.
        All measurements should be in millimeters unless otherwise specified.
        
        For CSG operations:
        - Use 'add' for base shapes
        - Use 'subtract' for holes, cutouts, and negative features
        - Position coordinates are relative to the origin (0,0,0) at center"""),
        
        ("user", "{prompt}")
    ])
    
    try:
        chain = extraction_prompt | structured_llm
        result = await chain.ainvoke({"prompt": prompt})
        
        # Convert Pydantic model to dict
        entities_dict = result.model_dump()
        
        return {
            "entities": entities_dict,
            "current_step": "extraction_complete"
        }
        
    except Exception as e:
        return {
            "entities": {},
            "current_step": "extraction_failed",
            "errors": [f"Entity extraction failed: {str(e)}"]
        }


async def generate_node(state: AgentState) -> Dict[str, Any]:
    """
    Generate OpenSCAD code from extracted entities.
    
    This node takes the structured entities and generates valid OpenSCAD
    source code. It incorporates error context from previous validation
    attempts to fix issues.
    
    Args:
        state: Current graph state with entities and any error history
        
    Returns:
        Updated state with generated SCAD code
    """
    entities = state.get("entities", {})
    errors = state.get("errors", [])
    retries = state.get("retries", 0)
    
    if not entities:
        return {
            "scad_code": "",
            "current_step": "generation_failed",
            "errors": ["No entities available for code generation"]
        }
    
    llm = get_llm()
    
    # Build context about previous errors if this is a retry
    error_context = ""
    if errors and retries > 0:
        error_context = f"""
        PREVIOUS COMPILATION ERRORS TO FIX:
        The following errors occurred during compilation. You MUST fix these issues:
        
        {" ".join(errors[-2:])}  # Include last 2 errors
        
        Provide corrected OpenSCAD code that resolves these specific errors.
        Common issues include:
        - Syntax errors (missing semicolons, brackets)
        - Invalid module names or parameters
        - Incorrect CSG operation ordering
        - Negative dimensions
        """
    
    generation_prompt = ChatPromptTemplate.from_messages([
        ("system", """You are an expert OpenSCAD programmer. Generate clean, valid, 
        and manufacturable OpenSCAD code based on the provided structured entities.
        
        GUIDELINES:
        1. Always start with a comment describing the part
        2. Use meaningful variable names based on the constraint names
        3. Ensure all dimensions are positive numbers
        4. Properly close all braces and add semicolons
        5. Use translate() for positioning features
        6. For subtractive features, wrap them in difference() with the base shape
        7. Keep code well-indented and readable
        
        OUTPUT FORMAT:
        Return ONLY the OpenSCAD code. No markdown, no explanations, no code blocks.
        Just pure .scad source code ready for compilation."""),
        
        ("user", """ENTITIES:
        {entities}
        
        {error_context}
        
        Generate the complete OpenSCAD code for this part.""")
    ])
    
    try:
        chain = generation_prompt | llm
        result = await chain.ainvoke({
            "entities": json.dumps(entities, indent=2),
            "error_context": error_context
        })
        
        scad_code = result.content.strip()
        
        # Remove markdown code blocks if present
        if scad_code.startswith("```"):
            lines = scad_code.split("\n")
            # Remove first line (```openscad or ```)
            if lines[0].startswith("```"):
                lines = lines[1:]
            # Remove last line (```)
            if lines and lines[-1].strip() == "```":
                lines = lines[:-1]
            scad_code = "\n".join(lines)
        
        return {
            "scad_code": scad_code,
            "current_step": "generation_complete"
        }
        
    except Exception as e:
        return {
            "scad_code": "",
            "current_step": "generation_failed",
            "errors": [f"Code generation failed: {str(e)}"]
        }


async def validate_node(state: AgentState) -> Dict[str, Any]:
    """
    Validate generated OpenSCAD code by compiling with OpenSCAD CLI.
    
    This node executes the actual compilation and routes based on success/failure.
    On failure, it captures the exact error message for the generator to fix.
    
    Args:
        state: Current graph state with SCAD code
        
    Returns:
        Updated state with validation results
    """
    scad_code = state.get("scad_code", "")
    retries = state.get("retries", 0)
    
    if not scad_code:
        return {
            "current_step": "validation_skipped",
            "errors": ["No SCAD code to validate"]
        }
    
    compiler = get_compiler()
    
    try:
        success, result = await compiler.compile(scad_code, "output")
        
        if success:
            return {
                "stl_path": result,
                "current_step": "validation_passed",
                "is_complete": True
            }
        else:
            # Compilation failed - capture error
            error_message = result
            
            return {
                "current_step": "validation_failed",
                "errors": [f"Retry {retries + 1}: {error_message}"],
                "is_complete": False
            }
            
    except Exception as e:
        return {
            "current_step": "validation_error",
            "errors": [f"Validation system error: {str(e)}"],
            "is_complete": False
        }


def should_retry(state: AgentState) -> Literal["generate", "end"]:
    """
    Conditional edge function to determine if we should retry generation.
    
    Routes back to generate node if:
    - Validation failed AND retries < max_retries
    
    Routes to end if:
    - Validation succeeded OR max retries exceeded
    """
    is_complete = state.get("is_complete", False)
    retries = state.get("retries", 0)
    
    if is_complete:
        return "end"
    
    if retries >= settings.max_retries:
        return "end"
    
    return "generate"
