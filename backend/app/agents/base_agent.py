"""Base agent class for all specialist agents."""
from abc import ABC, abstractmethod
from typing import Optional

from langchain_openai import ChatOpenAI

from app.core.config import settings
from app.agents.state import TaskNode, AgentState
from app.events.producer import producer
from app.core.streaming import stream_manager


class BaseAgent(ABC):
    """Abstract base class for all agents."""
    
    @property
    @abstractmethod
    def agent_type(self) -> str:
        """Return the agent type identifier."""
        pass
    
    @abstractmethod
    async def run(self, task: TaskNode, state: AgentState) -> str:
        """
        Execute the task and return output.
        
        Args:
            task: Task to execute
            state: Current agent state
            
        Returns:
            Task output as string
        """
        pass
    
    def _get_llm(self, model: Optional[str] = None, temperature: float = 0.7) -> ChatOpenAI:
        """
        Get LLM instance for agent use.
        
        Args:
            model: Model name (defaults to settings)
            temperature: Temperature for generation
            
        Returns:
            ChatOpenAI instance
        """
        return ChatOpenAI(
            model=model or "gpt-4o",
            temperature=temperature,
            openai_api_key=settings.openai_api_key if hasattr(settings, 'openai_api_key') else None
        )
    
    def _log_step(self, run_id: str, step: str, content: str) -> None:
        """
        Log agent step for observability.
        
        Args:
            run_id: Run identifier
            step: Step name
            content: Step content
        """
        print(f"[{self.agent_type}] Run {run_id} - {step}: {content[:100]}...")
    
    async def _emit_thought(
        self,
        run_id: str,
        workspace_id: str,
        task_id: str,
        thought: str,
        thought_type: str
    ) -> None:
        """
        Emit an agent thought event.
        
        Args:
            run_id: Run identifier
            workspace_id: Workspace identifier
            task_id: Task identifier
            thought: Thought content
            thought_type: Type of thought
        """
        await producer.publish_agent_thought(
            run_id,
            workspace_id,
            task_id,
            thought,
            thought_type
        )
        
        from app.events.event_types import AgentThoughtEvent
        event = AgentThoughtEvent(
            run_id=run_id,
            workspace_id=workspace_id,
            task_id=task_id,
            thought=thought,
            thought_type=thought_type
        )
        await stream_manager.broadcast(run_id, event)
