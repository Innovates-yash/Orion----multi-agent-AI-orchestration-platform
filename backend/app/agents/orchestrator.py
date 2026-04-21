"""LangGraph orchestrator for agent workflow execution."""
from datetime import datetime
from typing import Dict, Any, List

from langgraph.graph import StateGraph, END

from app.agents.state import AgentState, TaskNode
from app.agents.planner import PlannerAgent
from app.agents.research_agent import ResearchAgent
from app.agents.code_agent import CodeAgent
from app.agents.data_agent import DataAgent
from app.events.producer import producer
from app.core.streaming import stream_manager
from app.events.event_types import TaskStartedEvent, TaskCompletedEvent, TaskFailedEvent, RunCompletedEvent


# Agent types that require human approval
REQUIRES_APPROVAL = ["communication"]


class AgentOrchestrator:
    """Orchestrates agent workflow execution using LangGraph."""
    
    def __init__(self):
        """Initialize orchestrator with workflow graph and agents."""
        self.planner = PlannerAgent()
        self.agents = {
            "research": ResearchAgent(),
            "code": CodeAgent(),
            "data": DataAgent()
        }
        self.graph = self._build_graph()
    
    def _build_graph(self) -> StateGraph:
        """
        Build the LangGraph workflow.
        
        Returns:
            Compiled StateGraph
        """
        workflow = StateGraph(AgentState)
        
        workflow.add_node("plan_tasks", self._plan_tasks)
        workflow.add_node("route_tasks", self._route_tasks)
        workflow.add_node("execute_task", self._execute_task)
        workflow.add_node("check_completion", self._check_completion)
        workflow.add_node("handle_error", self._handle_error)
        
        workflow.set_entry_point("plan_tasks")
        
        workflow.add_edge("plan_tasks", "route_tasks")
        
        workflow.add_conditional_edges(
            "route_tasks",
            self._should_execute_or_complete,
            {
                "execute": "execute_task",
                "complete": "check_completion"
            }
        )
        
        workflow.add_edge("execute_task", "route_tasks")
        workflow.add_edge("check_completion", END)
        
        return workflow.compile()
    
    async def _plan_tasks(self, state: AgentState) -> Dict[str, Any]:
        """
        Plan tasks using PlannerAgent with memory context.
        
        Args:
            state: Current agent state
            
        Returns:
            Updated state with tasks
        """
        try:
            from app.db.session import AsyncSessionLocal
            from app.services import memory_service
            
            async with AsyncSessionLocal() as db:
                context = await memory_service.get_relevant_context(
                    db,
                    state["workspace_id"],
                    state["goal"]
                )
            
            goal_with_context = state["goal"]
            if context:
                goal_with_context = f"{context}\n\n# Current Goal\n{state['goal']}"
            
            planner_output = await self.planner.plan(goal_with_context, state["workspace_id"])
            
            return {
                "tasks": planner_output["tasks"],
                "status": "running"
            }
        except Exception as e:
            return {
                "error": str(e),
                "status": "failed"
            }
    
    def _route_tasks(self, state: AgentState) -> Dict[str, Any]:
        """
        Route to next ready task or completion.
        
        Args:
            state: Current agent state
            
        Returns:
            Updated state
        """
        ready_tasks = self._get_ready_tasks(state["tasks"])
        
        if ready_tasks:
            return {
                "current_task_id": ready_tasks[0]["id"]
            }
        
        return {
            "current_task_id": None
        }
    
    def _get_ready_tasks(self, tasks: List[TaskNode]) -> List[TaskNode]:
        """
        Get tasks that are ready to execute (dependencies met).
        
        Args:
            tasks: List of all tasks
            
        Returns:
            List of ready tasks
        """
        completed_task_ids = {t["id"] for t in tasks if t["status"] == "completed"}
        
        ready = []
        for task in tasks:
            if task["status"] == "pending":
                deps_met = all(dep_id in completed_task_ids for dep_id in task["depends_on"])
                if deps_met:
                    ready.append(task)
        
        return ready
    
    async def _execute_task(self, state: AgentState) -> Dict[str, Any]:
        """
        Execute current task using appropriate agent.
        
        Args:
            state: Current agent state
            
        Returns:
            Updated state with task output
        """
        current_task_id = state.get("current_task_id")
        if not current_task_id:
            return {}
        
        tasks = state["tasks"]
        current_task = None
        
        for task in tasks:
            if task["id"] == current_task_id:
                current_task = task
                break
        
        if not current_task:
            return {}
        
        # Check if approval required
        if current_task["agent_type"] in REQUIRES_APPROVAL:
            await self._handle_approval(current_task, state)
        
        task["status"] = "running"
        task["started_at"] = datetime.utcnow().isoformat()
        
        # Emit task started event
        event = TaskStartedEvent(
            run_id=state["run_id"],
            workspace_id=state["workspace_id"],
            task_id=current_task["id"],
            task_title=current_task["title"],
            agent_type=current_task["agent_type"]
        )
        await producer.publish(event)
        await stream_manager.broadcast(state["run_id"], event)
        
        try:
            agent = self.agents.get(current_task["agent_type"])
            
            if agent:
                output = await agent.run(current_task, state)
                task["status"] = "completed"
                task["output"] = output
                
                # Emit task completed event
                completed_event = TaskCompletedEvent(
                    run_id=state["run_id"],
                    workspace_id=state["workspace_id"],
                    task_id=current_task["id"],
                    output_preview=output[:200] if output else ""
                )
                await producer.publish(completed_event)
                await stream_manager.broadcast(state["run_id"], completed_event)
            else:
                task["status"] = "completed"
                task["output"] = f"Agent type '{current_task['agent_type']}' not yet implemented"
            
            task["completed_at"] = datetime.utcnow().isoformat()
            
        except Exception as e:
            task["status"] = "failed"
            task["output"] = f"Error: {str(e)}"
            task["completed_at"] = datetime.utcnow().isoformat()
            
            # Emit task failed event
            failed_event = TaskFailedEvent(
                run_id=state["run_id"],
                workspace_id=state["workspace_id"],
                task_id=current_task["id"],
                error=str(e)
            )
            await producer.publish(failed_event)
            await stream_manager.broadcast(state["run_id"], failed_event)
        
        return {
            "tasks": tasks,
            "agent_outputs": {
                **state.get("agent_outputs", {}),
                current_task_id: task["output"]
            }
        }
    
    async def _handle_approval(self, task: TaskNode, state: AgentState) -> None:
        """
        Handle human-in-the-loop approval for sensitive tasks.
        
        Args:
            task: Task requiring approval
            state: Current agent state
        """
        from app.db.redis import RedisClient
        import asyncio
        
        task["status"] = "awaiting_approval"
        
        # Publish approval required event
        await producer.publish_approval_required(
            state["run_id"],
            state["workspace_id"],
            task["id"],
            f"Task '{task['title']}' requires approval before execution",
            {"task": task}
        )
        
        # Wait for approval (check Redis key)
        redis = RedisClient.get_client()
        if redis:
            approval_key = f"approval:{task['id']}"
            
            # Wait up to 30 minutes for approval
            for _ in range(1800):  # 30 minutes * 60 seconds
                approval = await redis.get(approval_key)
                if approval:
                    if approval == "approved":
                        await redis.delete(approval_key)
                        return
                    else:
                        raise Exception("Task rejected by user")
                
                await asyncio.sleep(1)
            
            raise Exception("Approval timeout (30 minutes)")
    
    def _check_completion(self, state: AgentState) -> Dict[str, Any]:
        """
        Check if all tasks are completed.
        
        Args:
            state: Current agent state
            
        Returns:
            Updated state with final status
        """
        all_completed = all(t["status"] == "completed" for t in state["tasks"])
        
        if all_completed:
            # Emit run completed event
            completed_count = sum(1 for t in state["tasks"] if t["status"] == "completed")
            
            import asyncio
            asyncio.create_task(self._emit_run_completed(state, completed_count))
            
            return {"status": "completed"}
        else:
            return {"status": "running"}
    
    async def _emit_run_completed(self, state: AgentState, completed_count: int) -> None:
        """
        Emit run completed event.
        
        Args:
            state: Agent state
            completed_count: Number of completed tasks
        """
        event = RunCompletedEvent(
            run_id=state["run_id"],
            workspace_id=state["workspace_id"],
            total_tasks=len(state["tasks"]),
            completed_tasks=completed_count,
            total_cost_usd=0.0  # Will be calculated later
        )
        await producer.publish(event)
        await stream_manager.broadcast(state["run_id"], event)
    
    def _should_execute_or_complete(self, state: AgentState) -> str:
        """
        Determine if we should execute a task or check completion.
        
        Args:
            state: Current agent state
            
        Returns:
            "execute" or "complete"
        """
        if state.get("current_task_id"):
            return "execute"
        return "complete"
    
    async def _handle_error(self, state: AgentState) -> Dict[str, Any]:
        """
        Handle errors in workflow.
        
        Args:
            state: Current agent state
            
        Returns:
            Updated state with error status
        """
        return {
            "status": "failed"
        }
    
    async def run_workflow(self, goal: str, run_id: str, workspace_id: str) -> AgentState:
        """
        Run the complete agent workflow.
        
        Args:
            goal: User's goal
            run_id: Run identifier
            workspace_id: Workspace identifier
            
        Returns:
            Final agent state
        """
        initial_state: AgentState = {
            "goal": goal,
            "tasks": [],
            "current_task_id": None,
            "agent_outputs": {},
            "error": None,
            "status": "pending",
            "workspace_id": workspace_id,
            "run_id": run_id
        }
        
        final_state = await self.graph.ainvoke(initial_state)
        return final_state
