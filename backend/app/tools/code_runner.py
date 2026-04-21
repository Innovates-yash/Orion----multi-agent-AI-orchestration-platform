"""E2B code execution sandbox tool."""
import asyncio
import os
import subprocess
from dataclasses import dataclass
from typing import Optional

from app.tools.registry import BaseTool


@dataclass
class CodeResult:
    """Result from code execution."""
    
    stdout: str
    stderr: str
    exit_code: int
    success: bool


class E2BSandboxTool(BaseTool):
    """Tool for executing code in E2B sandbox."""
    
    name = "e2b_sandbox"
    description = "Execute Python code in a secure sandbox"
    
    def __init__(self):
        """Initialize E2B sandbox tool."""
        self.api_key = os.getenv("E2B_API_KEY")
    
    async def execute(self, code: str, language: str = "python") -> CodeResult:
        """
        Execute code in E2B sandbox or local subprocess.
        
        Args:
            code: Code to execute
            language: Programming language (default: python)
            
        Returns:
            CodeResult with stdout, stderr, exit_code, success
        """
        if self.api_key:
            return await self._execute_e2b(code, language)
        else:
            return await self._execute_local(code, language)
    
    async def _execute_e2b(self, code: str, language: str) -> CodeResult:
        """
        Execute code using E2B SDK.
        
        Args:
            code: Code to execute
            language: Programming language
            
        Returns:
            CodeResult
        """
        try:
            from e2b_code_interpreter import AsyncCodeInterpreter
            
            async with AsyncCodeInterpreter(api_key=self.api_key) as sandbox:
                execution = await sandbox.notebook.exec_cell(code, timeout=30)
                
                stdout = "\n".join([str(r) for r in execution.results])
                stderr = execution.error.value if execution.error else ""
                success = execution.error is None
                
                print(f"[E2B] Executed code, success: {success}")
                
                return CodeResult(
                    stdout=stdout,
                    stderr=stderr,
                    exit_code=0 if success else 1,
                    success=success
                )
                
        except ImportError:
            print("[E2B] SDK not installed, falling back to local execution")
            return await self._execute_local(code, language)
            
        except Exception as e:
            print(f"[E2B] Error: {e}")
            return CodeResult(
                stdout="",
                stderr=str(e),
                exit_code=1,
                success=False
            )
    
    async def _execute_local(self, code: str, language: str) -> CodeResult:
        """
        Execute code locally using subprocess (dev mode).
        
        Args:
            code: Code to execute
            language: Programming language
            
        Returns:
            CodeResult
        """
        if language != "python":
            return CodeResult(
                stdout="",
                stderr=f"Language {language} not supported in local mode",
                exit_code=1,
                success=False
            )
        
        try:
            process = await asyncio.create_subprocess_exec(
                "python", "-c", code,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )
            
            try:
                stdout, stderr = await asyncio.wait_for(
                    process.communicate(),
                    timeout=30.0
                )
                
                stdout_str = stdout.decode() if stdout else ""
                stderr_str = stderr.decode() if stderr else ""
                exit_code = process.returncode or 0
                
                print(f"[LocalExec] Executed code, exit_code: {exit_code}")
                
                return CodeResult(
                    stdout=stdout_str,
                    stderr=stderr_str,
                    exit_code=exit_code,
                    success=exit_code == 0
                )
                
            except asyncio.TimeoutError:
                process.kill()
                return CodeResult(
                    stdout="",
                    stderr="Execution timeout (30s)",
                    exit_code=1,
                    success=False
                )
                
        except Exception as e:
            print(f"[LocalExec] Error: {e}")
            return CodeResult(
                stdout="",
                stderr=str(e),
                exit_code=1,
                success=False
            )
