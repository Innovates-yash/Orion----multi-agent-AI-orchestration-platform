"""Planner agent for decomposing goals into task DAGs."""
import json
import uuid
from typing import List

from langchain_core.messages import SystemMessage, HumanMessage

from app.agents.base_agent import BaseAgent
from app.agents.state import TaskNode, PlannerOutput, AgentState


class PlannerAgent(BaseAgent):
    """Agent that plans and decomposes user goals into executable tasks."""
    
    @property
    def agent_type(self) -> str:
        """Return agent type identifier."""
        return "planner"
    
    async def run(self, task: TaskNode, state: AgentState) -> str:
        """
        Not used for planner - use plan() method instead.
        
        Args:
            task: Task node
            state: Agent state
            
        Returns:
            Empty string
        """
        return ""
    
    async def plan(self, goal: str, workspace_id: str) -> PlannerOutput:
        """
        Plan and decompose a goal into a task DAG.
        
        Args:
            goal: User's goal description
            workspace_id: Workspace identifier
            
        Returns:
            PlannerOutput with tasks and reasoning
            
        Raises:
            ValueError: If LLM output is malformed
        """
        llm = self._get_llm(temperature=0.3)
        
        system_prompt = """You are an expert task planner for an AI agent system.

Your job is to break down user goals into a structured task DAG (Directed Acyclic Graph).

Available agent types:
- research: Web search, scraping, information gathering
- code: Writing and executing code, data processing
- data: SQL queries, data analysis, visualization
- communication: Sending emails, messages, notifications

Output ONLY valid JSON in this exact format:
{
  "reasoning": "Brief explanation of your planning approach",
  "tasks": [
    {
      "id": "task_1",
      "title": "Short task title",
      "description": "Detailed task description",
      "agent_type": "research|code|data|communication",
      "depends_on": []
    }
  ]
}

Rules:
1. Each task must have a unique id (task_1, task_2, etc.)
2. depends_on contains task IDs that must complete first
3. Tasks with no dependencies can run in parallel
4. Keep tasks focused and atomic
5. Output ONLY the JSON, no markdown, no explanations outside JSON"""

        messages = [
            SystemMessage(content=system_prompt),
            HumanMessage(content=f"Goal: {goal}")
        ]
        
        self._log_step("planner", "planning", goal)
        
        response = await llm.ainvoke(messages)
        response_text = response.content.strip()
        
        if response_text.startswith("```json"):
            response_text = response_text.split("```json")[1].split("```")[0].strip()
        elif response_text.startswith("```"):
            response_text = response_text.split("```")[1].split("```")[0].strip()
        
        try:
            parsed = json.loads(response_text)
        except json.JSONDecodeError as e:
            raise ValueError(f"Failed to parse planner output as JSON: {e}\nOutput: {response_text}")
        
        if "tasks" not in parsed:
            raise ValueError(f"Planner output missing 'tasks' field: {parsed}")
        
        tasks: List[TaskNode] = []
        for task_data in parsed["tasks"]:
            if not all(k in task_data for k in ["id", "title", "description", "agent_type"]):
                raise ValueError(f"Task missing required fields: {task_data}")
            
            if task_data["agent_type"] not in ["research", "code", "data", "communication"]:
                raise ValueError(f"Invalid agent_type: {task_data['agent_type']}")
            
            tasks.append(TaskNode(
                id=task_data["id"],
                title=task_data["title"],
                description=task_data["description"],
                agent_type=task_data["agent_type"],
                depends_on=task_data.get("depends_on", []),
                status="pending",
                output=None
            ))
        
        return PlannerOutput(
            tasks=tasks,
            reasoning=parsed.get("reasoning", "")
        )
