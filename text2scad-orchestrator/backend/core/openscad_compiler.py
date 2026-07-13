"""
OpenSCAD Compiler Wrapper.
Provides async subprocess execution for OpenSCAD CLI with strict error handling.
"""

import asyncio
import os
from pathlib import Path
from typing import Tuple, Optional
from core.config import settings


class OpenSCADCompiler:
    """
    Async wrapper around the OpenSCAD CLI.
    Handles .scad file compilation to .stl with comprehensive error capture.
    """

    def __init__(self, workspace_dir: Optional[str] = None):
        self.workspace_dir = Path(workspace_dir or settings.workspace_dir)
        self.openscad_binary = settings.openscad_binary
        
        # Ensure workspace directory exists
        self.workspace_dir.mkdir(parents=True, exist_ok=True)

    async def compile(
        self, 
        scad_code: str, 
        output_filename: str = "temp"
    ) -> Tuple[bool, str]:
        """
        Compile OpenSCAD code to STL format.
        
        Args:
            scad_code: The OpenSCAD source code as a string
            output_filename: Base filename for output (without extension)
            
        Returns:
            Tuple of (success: bool, result: str)
            - On success: (True, path_to_stl_file)
            - On failure: (False, error_message_from_stderr)
        """
        scad_path = self.workspace_dir / f"{output_filename}.scad"
        stl_path = self.workspace_dir / f"{output_filename}.stl"
        
        try:
            # Write SCAD code to file
            scad_path.write_text(scad_code, encoding='utf-8')
            
            # Build command arguments
            cmd = [
                self.openscad_binary,
                "-o", str(stl_path),
                str(scad_path)
            ]
            
            # Execute OpenSCAD asynchronously
            process = await asyncio.create_subprocess_exec(
                *cmd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
                cwd=str(self.workspace_dir)
            )
            
            # Wait for completion and capture output
            stdout, stderr = await process.communicate()
            
            # Decode stderr (OpenSCAD outputs errors here)
            stderr_str = stderr.decode('utf-8', errors='replace').strip()
            stdout_str = stdout.decode('utf-8', errors='replace').strip()
            
            # Check return code
            if process.returncode != 0:
                return False, stderr_str or stdout_str or f"OpenSCAD exited with code {process.returncode}"
            
            # Verify STL file was created
            if not stl_path.exists():
                return False, "STL file was not generated despite successful exit code"
            
            return True, str(stl_path)
            
        except FileNotFoundError:
            return False, f"OpenSCAD binary not found at '{self.openscad_binary}'. Ensure OpenSCAD is installed."
        except PermissionError as e:
            return False, f"Permission denied: {str(e)}"
        except Exception as e:
            return False, f"Unexpected error during compilation: {str(e)}"

    def get_stl_content(self, stl_path: str) -> bytes:
        """
        Read STL file content as bytes for serving.
        
        Args:
            stl_path: Path to the STL file
            
        Returns:
            Binary content of the STL file
        """
        path = Path(stl_path)
        if not path.exists():
            raise FileNotFoundError(f"STL file not found: {stl_path}")
        return path.read_bytes()


# Singleton instance for reuse
_compiler_instance: Optional[OpenSCADCompiler] = None


def get_compiler() -> OpenSCADCompiler:
    """Get or create the compiler singleton."""
    global _compiler_instance
    if _compiler_instance is None:
        _compiler_instance = OpenSCADCompiler()
    return _compiler_instance
