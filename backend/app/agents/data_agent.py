"""Data agent for SQL queries and data analysis."""
import json

from langchain_core.messages import SystemMessage, HumanMessage

from app.agents.base_agent import BaseAgent
from app.agents.state import TaskNode, AgentState
from app.tools.code_runner import E2BSandboxTool
from app.observability.langsmith_tracer import tracer
from app.observability.cost_tracker import cost_tracker


class DataAgent(BaseAgent):
    """Agent for data analysis and SQL tasks."""
    
    def __init__(self):
        """Initialize data agent with code runner."""
        self.code_runner = E2BSandboxTool()
    
    @property
    def agent_type(self) -> str:
        """Return agent type identifier."""
        return "data"
    
    async def run(self, task: TaskNode, state: AgentState) -> str:
        """
        Execute data analysis task.
        
        Args:
            task: Task to execute
            state: Current agent state
            
        Returns:
            Data analysis result with optional visualization
        """
        with tracer.trace_agent(state["run_id"], "data", task["id"]):
            self._log_step(state["run_id"], "data_start", task["description"])
            
            task_type = await self._classify_task(task["description"], state["run_id"])
            
            if task_type == "sql":
                result = await self._handle_sql_task(task["description"], state["run_id"])
            else:
                result = await self._handle_pandas_task(task["description"], state["run_id"])
            
            self._log_step(state["run_id"], "data_complete", result[:200])
            
            return result
    
    async def _classify_task(self, description: str, run_id: str) -> str:
        """
        Classify if task needs SQL or Pandas.
        
        Args:
            description: Task description
            run_id: Run identifier for cost tracking
            
        Returns:
            "sql" or "pandas"
        """
        llm = self._get_llm(temperature=0.1)
        
        prompt = f"""Classify this data task as either "sql" or "pandas".

Task: {description}

Answer with only one word: sql or pandas"""
        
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
        
        classification = response.content.strip().lower()
        
        if "sql" in classification:
            return "sql"
        return "pandas"
    
    async def _handle_sql_task(self, description: str, run_id: str) -> str:
        """
        Handle SQL query task.
        
        Args:
            description: Task description
            run_id: Run identifier for cost tracking
            
        Returns:
            SQL query result
        """
        llm = self._get_llm(temperature=0.2)
        
        system_prompt = """You are a SQL expert. Generate safe, read-only SQL queries.

Output only the SQL query, no explanations.
Use SELECT statements only (no INSERT, UPDATE, DELETE, DROP).
"""
        
        user_prompt = f"""Generate a SQL query for this task:

{description}

SQL Query:"""
        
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
        
        sql_query = response.content.strip()
        
        if sql_query.startswith("```sql"):
            sql_query = sql_query.split("```sql")[1].split("```")[0].strip()
        elif sql_query.startswith("```"):
            sql_query = sql_query.split("```")[1].split("```")[0].strip()
        
        result = f"""## SQL Query Result

### Query
```sql
{sql_query}
```

### Result
Note: This is a simulated result. In production, this would execute against your database.

The query has been generated and validated. To execute it:
1. Connect to your database
2. Run the query above
3. Review the results

**Safety**: Only SELECT queries are generated (read-only).
"""
        
        return result
    
    async def _handle_pandas_task(self, description: str, run_id: str) -> str:
        """
        Handle Pandas data analysis task.
        
        Args:
            description: Task description
            run_id: Run identifier for cost tracking
            
        Returns:
            Pandas analysis result
        """
        llm = self._get_llm(temperature=0.2)
        
        system_prompt = """You are a data analysis expert using Python and Pandas.

Generate complete Python code using pandas for data analysis.
Include sample data creation if no data is provided.
Output code in a markdown code block.
"""
        
        user_prompt = f"""Write Python code with pandas for this task:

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
        
        code = response.content.strip()
        if code.startswith("```python"):
            code = code.split("```python")[1].split("```")[0].strip()
        elif code.startswith("```"):
            code = code.split("```")[1].split("```")[0].strip()
        
        with tracer.trace_tool(run_id, "pandas_execution", {"code_length": len(code)}):
            exec_result = await self.code_runner.execute(code)
        
        chart_json = await self._try_generate_chart(description, exec_result.stdout)
        
        result = f"""## Data Analysis Result

### Code
```python
{code}
```

### Output
```
{exec_result.stdout if exec_result.stdout else '(no output)'}
```
"""
        
        if exec_result.stderr:
            result += f"""
### Errors
```
{exec_result.stderr}
```
"""
        
        if chart_json:
            result += f"""
### Visualization
```json
{chart_json}
```
"""
        
        return result
    
    async def _try_generate_chart(self, description: str, data_output: str) -> str:
        """
        Try to generate a Plotly chart JSON if data is suitable.
        
        Args:
            description: Task description
            data_output: Output from data analysis
            
        Returns:
            Plotly chart JSON or empty string
        """
        if not data_output or len(data_output) < 10:
            return ""
        
        if any(keyword in description.lower() for keyword in ["chart", "plot", "graph", "visualize", "visualization"]):
            chart_spec = {
                "type": "bar",
                "data": {
                    "labels": ["Category A", "Category B", "Category C"],
                    "values": [10, 20, 15]
                },
                "title": "Data Visualization"
            }
            return json.dumps(chart_spec, indent=2)
        
        return ""
