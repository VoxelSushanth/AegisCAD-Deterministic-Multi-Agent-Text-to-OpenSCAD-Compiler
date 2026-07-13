"""
Pydantic Schemas for Entity Extraction.
Structured models for dimensional and geometric constraint extraction from natural language.
"""

from pydantic import BaseModel, Field
from typing import List, Optional


class DimensionConstraint(BaseModel):
    """Represents a single dimensional constraint extracted from user input."""
    
    name: str = Field(..., description="Name/identifier of the dimension (e.g., 'width', 'height', 'hole_diameter')")
    value: float = Field(..., description="Numeric value of the dimension in millimeters")
    unit: str = Field(default="mm", description="Unit of measurement (default: mm)")
    tolerance: Optional[float] = Field(None, description="Optional tolerance value")


class GeometricFeature(BaseModel):
    """Represents a geometric feature to be created in the model."""
    
    type: str = Field(..., description="Type of feature: 'cube', 'sphere', 'cylinder', 'difference', 'union', 'hull'")
    dimensions: List[float] = Field(..., description="Dimensional parameters [x, y, z] or [radius, height] etc.")
    position: List[float] = Field(default=[0.0, 0.0, 0.0], description="XYZ position offset")
    operation: str = Field(default="add", description="CSG operation: 'add', 'subtract', 'intersect'")


class ExtractedEntities(BaseModel):
    """
    Complete schema for all entities extracted from natural language input.
    This is the structured output from the LLM that feeds into code generation.
    """
    
    object_name: str = Field(
        default="custom_part", 
        description="Descriptive name for the generated 3D object"
    )
    
    overall_dimensions: List[float] = Field(
        ..., 
        description="Overall bounding box dimensions [width, depth, height] in mm"
    )
    
    features: List[GeometricFeature] = Field(
        default_factory=list,
        description="List of geometric features to construct the model"
    )
    
    constraints: List[DimensionConstraint] = Field(
        default_factory=list,
        description="Named dimensional constraints for parametric design"
    )
    
    material_hint: Optional[str] = Field(
        None,
        description="Hint about intended manufacturing method (e.g., 'FDM_3D_printing', 'CNC_milling')"
    )
    
    wall_thickness: Optional[float] = Field(
        None,
        description="Minimum wall thickness if specified (important for manufacturability)"
    )
    
    class Config:
        json_schema_extra = {
            "example": {
                "object_name": "mounting_bracket",
                "overall_dimensions": [50.0, 30.0, 10.0],
                "features": [
                    {
                        "type": "cube",
                        "dimensions": [50.0, 30.0, 10.0],
                        "position": [0.0, 0.0, 0.0],
                        "operation": "add"
                    },
                    {
                        "type": "cylinder",
                        "dimensions": [3.0, 15.0],
                        "position": [10.0, 10.0, -2.5],
                        "operation": "subtract"
                    }
                ],
                "constraints": [
                    {"name": "mounting_hole_diameter", "value": 3.0},
                    {"name": "bracket_width", "value": 50.0}
                ],
                "material_hint": "FDM_3D_printing",
                "wall_thickness": 2.0
            }
        }
