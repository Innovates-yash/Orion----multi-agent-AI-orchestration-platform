"""LangSmith tracing for LLM calls."""
import os
from contextlib import contextmanager
from typing import Optional, Dict, Any


class AgentFlowTracer:
    """Tracer for LangSmith integration."""
    
    def __init__(self):
        """Initialize LangSmith tracer."""
        self.api_key = os.getenv("LANGCHAIN_API_KEY")
        self.project = os.getenv("LANGCHAIN_PROJECT", "agentflow")
        self.tracing_enabled = os.getenv("LANGCHAIN_TRACING_V2", "false").lower() == "true"
        
        if self.tracing_enabled and self.api_key:
            self._initialize_client()
        else:
            print("[LangSmith] Tracing disabled or API key not set")
    
    def _initialize_client(self) -> None:
        """Initialize LangSmith client."""
        try:
            from langsmith import Client
            
            self.client = Client(api_key=self.api_key)
            print(f"[LangSmith] Initialized for project: {self.project}")
            
        except ImportError:
            print("[LangSmith] langsmith package not installed")
            self.tracing_enabled = False
        except Exception as e:
            print(f"[LangSmith] Failed to initialize: {e}")
            self.tracing_enabled = False
    
    @contextmanager
    def trace_run(self, run_id: str, goal: str, workspace_id: str):
        """
        Create top-level LangSmith run trace.
        
        Args:
            run_id: Run identifier
            goal: User's goal
            workspace_id: Workspace identifier
            
        Yields:
            Trace context
        """
        if not self.tracing_enabled:
            yield None
            return
        
        try:
            print(f"[LangSmith] Tracing run {run_id}")
            # LangSmith tracing is automatic with LangChain
            yield {"run_id": run_id, "goal": goal}
        except Exception as e:
            print(f"[LangSmith] Error in trace_run: {e}")
            yield None
    
    @contextmanager
    def trace_agent(self, run_id: str, agent_type: str, task_id: str):
        """
        Create agent-level trace.
        
        Args:
            run_id: Run identifier
            agent_type: Type of agent
            task_id: Task identifier
            
        Yields:
            Trace context
        """
        if not self.tracing_enabled:
            yield None
            return
        
        try:
            print(f"[LangSmith] Tracing agent {agent_type} for task {task_id}")
            yield {"agent_type": agent_type, "task_id": task_id}
        except Exception as e:
            print(f"[LangSmith] Error in trace_agent: {e}")
            yield None
    
    @contextmanager
    def trace_tool(self, run_id: str, tool_name: str, input_data: Any):
        """
        Create tool-level trace.
        
        Args:
            run_id: Run identifier
            tool_name: Name of tool
            input_data: Tool input
            
        Yields:
            Trace context
        """
        if not self.tracing_enabled:
            yield None
            return
        
        try:
            print(f"[LangSmith] Tracing tool {tool_name}")
            yield {"tool_name": tool_name}
        except Exception as e:
            print(f"[LangSmith] Error in trace_tool: {e}")
            yield None
    
    def log_llm_call(
        self,
        run_id: str,
        model: str,
        prompt_tokens: int,
        completion_tokens: int,
        cost: float
    ) -> None:
        """
        Log LLM call metrics.
        
        Args:
            run_id: Run identifier
            model: Model name
            prompt_tokens: Input tokens
            completion_tokens: Output tokens
            cost: Cost in USD
        """
        if not self.tracing_enabled:
            return
        
        print(f"[LangSmith] LLM call - Model: {model}, Tokens: {prompt_tokens + completion_tokens}, Cost: ${cost:.6f}")


tracer = AgentFlowTracer()
