"""
LangGraph Workflow Graph Definition.
Compiles the orchestration DAG with nodes, state, and conditional edges.
"""

from langgraph.graph import StateGraph, END
from agent.state import AgentState
from agent.nodes import extract_node, generate_node, validate_node, should_retry


def create_workflow_graph() -> StateGraph:
    """
    Build and compile the LangGraph workflow for Text2SCAD orchestration.
    
    The graph follows this flow:
    1. START -> extract_node (Extract entities from prompt)
    2. extract_node -> generate_node (Generate OpenSCAD code)
    3. generate_node -> validate_node (Compile and validate)
    4. validate_node -> [conditional] -> generate_node (retry) or END
    
    Returns:
        Compiled StateGraph ready for execution
    """
    
    # Initialize the graph with typed state
    workflow = StateGraph(AgentState)
    
    # Add all nodes to the graph
    workflow.add_node("extract", extract_node)
    workflow.add_node("generate", generate_node)
    workflow.add_node("validate", validate_node)
    
    # Define the entry point
    workflow.set_entry_point("extract")
    
    # Add edges between nodes
    workflow.add_edge("extract", "generate")
    workflow.add_edge("generate", "validate")
    
    # Add conditional edge from validate back to generate (for retries)
    workflow.add_conditional_edges(
        "validate",
        should_retry,
        {
            "generate": "generate",
            "end": END
        }
    )
    
    # Compile the graph
    app = workflow.compile()
    
    return app


# Create singleton instance
_graph_instance = None


def get_workflow():
    """Get or create the workflow graph singleton."""
    global _graph_instance
    if _graph_instance is None:
        _graph_instance = create_workflow_graph()
    return _graph_instance
