"""Code agent for writing and executing code."""
import re

from langchain_core.messages import SystemMessage, HumanMessage

from app.agents.base_agent import BaseAgent
from app.agents.state import TaskNode, AgentState
from app.tools.code_runner import E2BSandboxTool
from app.observability.langsmith_tracer import tracer
from app.observability.cost_tracker import cost_tracker


class CodeAgent(BaseAgent):
    """Agent for code generation and execution tasks."""
    
    def __init__(self):
        """Initialize code agent with execution tool."""
        self.code_runner = E2BSandboxTool()
    
    @property
    def agent_type(self) -> str:
        """Return agent type identifier."""
        return "code"
    
    async def run(self, task: TaskNode, state: AgentState) -> str:
        """
        Execute code generation and execution task.
        
        Args:
            task: Task to execute
            state: Current agent state
            
        Returns:
            Formatted result with code and output
        """
        with tracer.trace_agent(state["run_id"], "code", task["id"]):
            self._log_step(state["run_id"], "code_start", task["description"])
            
            code = await self._generate_code(task["description"], state["run_id"])
            
            with tracer.trace_tool(state["run_id"], "code_execution", {"code_length": len(code)}):
                result = await self.code_runner.execute(code)
            
            if not result.success:
                self._log_step(state["run_id"], "code_error", result.stderr)
                
                fixed_code = await self._fix_code(code, result.stderr, state["run_id"])
                result = await self.code_runner.execute(fixed_code)
                code = fixed_code
            
            output = self._format_result(code, result)
            
            self._log_step(state["run_id"], "code_complete", f"Success: {result.success}")
            
            return output
    
    async def _generate_code(self, description: str, run_id: str) -> str:
        """
        Generate Python code from task description.
        
        Args:
            description: Task description
            run_id: Run identifier for cost tracking
            
        Returns:
            Generated Python code
        """
        llm = self._get_llm(temperature=0.2)
        
        system_prompt = """You are an expert Python programmer.

Write complete, runnable Python code only. No explanations outside the code.
Output the code in a markdown code block.

Rules:
- Write clean, working code
- Include necessary imports
- Add brief comments
- Handle errors gracefully
- Print results clearly"""
        
        user_prompt = f"""Write Python code for this task:

{description}

Code:"""
        
        messages = [
            SystemMessage(content=system_prompt),
            HumanMessage(content=user_prompt)
        ]
        
        response = await llm.ainvoke(messages)
        
        # Track cost
        if hasattr(response, 'response_metadata') and 'token_usage' in response.response_metadata:
            usage = response.response_metadata['token_usage']
            prompt_tokens = usage.get('prompt_tokens', 0)
            completion_tokens = usage.get('completion_tokens', 0)
            
            from app.db.session import async_session_maker
            async with async_session_maker() as db:
                await cost_tracker.record_cost(
                    db, run_id, "gpt-4o", prompt_tokens, completion_tokens
                )
                await db.commit()
        
        code = self._extract_code_from_markdown(response.content)
        
        return code
    
    def _extract_code_from_markdown(self, text: str) -> str:
        """
        Extract code from markdown code blocks.
        
        Args:
            text: Text potentially containing markdown code blocks
            
        Returns:
            Extracted code
        """
        pattern = r"```(?:python)?\n(.*?)```"
        matches = re.findall(pattern, text, re.DOTALL)
        
        if matches:
            return matches[0].strip()
        
        return text.strip()
    
    async def _fix_code(self, code: str, error: str, run_id: str) -> str:
        """
        Attempt to fix code based on error message.
        
        Args:
            code: Original code
            error: Error message
            run_id: Run identifier for cost tracking
            
        Returns:
            Fixed code
        """
        llm = self._get_llm(temperature=0.2)
        
        prompt = f"""The following Python code produced an error. Fix it.

Original Code:
```python
{code}
```

Error:
{error}

Provide only the fixed code in a markdown code block:"""
        
        response = await llm.ainvoke([HumanMessage(content=prompt)])
        
        # Track cost
        if hasattr(response, 'response_metadata') and 'token_usage' in response.response_metadata:
            usage = response.response_metadata['token_usage']
            prompt_tokens = usage.get('prompt_tokens', 0)
            completion_tokens = usage.get('completion_tokens', 0)
            
            from app.db.session import async_session_maker
            async with async_session_maker() as db:
                await cost_tracker.record_cost(
                    db, run_id, "gpt-4o", prompt_tokens, completion_tokens
                )
                await db.commit()
        
        fixed_code = self._extract_code_from_markdown(response.content)
        
        return fixed_code
    
    def _format_result(self, code: str, result) -> str:
        """
        Format code execution result.
        
        Args:
            code: Executed code
            result: CodeResult object
            
        Returns:
            Formatted markdown result
        """
        output = f"""## Code Execution Result

### Code
```python
{code}
```

### Output
```
{result.stdout if result.stdout else '(no output)'}
```
"""
        
        if result.stderr:
            output += f"""
### Errors
```
{result.stderr}
```
"""
        
        output += f"""
### Status
- Exit Code: {result.exit_code}
- Success: {result.success}
"""
        
        return output
