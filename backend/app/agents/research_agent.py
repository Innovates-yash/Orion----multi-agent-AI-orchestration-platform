"""Research agent for web search and information gathering."""
import asyncio
from typing import List

from langchain_core.messages import SystemMessage, HumanMessage

from app.agents.base_agent import BaseAgent
from app.agents.state import TaskNode, AgentState
from app.tools.web_search import TavilySearchTool
from app.tools.browser import PlaywrightBrowserTool
from app.observability.langsmith_tracer import tracer
from app.observability.cost_tracker import cost_tracker
from app.core.dependencies import get_db


class ResearchAgent(BaseAgent):
    """Agent for research tasks using web search and scraping."""
    
    def __init__(self):
        """Initialize research agent with tools."""
        self.search_tool = TavilySearchTool()
        self.browser_tool = PlaywrightBrowserTool()
    
    @property
    def agent_type(self) -> str:
        """Return agent type identifier."""
        return "research"
    
    async def run(self, task: TaskNode, state: AgentState) -> str:
        """
        Execute research task.
        
        Args:
            task: Task to execute
            state: Current agent state
            
        Returns:
            Research summary as markdown
        """
        with tracer.trace_agent(state["run_id"], "research", task["id"]):
            self._log_step(state["run_id"], "research_start", task["description"])
            
            queries = await self._extract_search_queries(task["description"], state["run_id"])
            
            all_results = []
            with tracer.trace_tool(state["run_id"], "tavily_search", {"queries": queries}):
                search_tasks = [
                    self.search_tool.search(query, max_results=3)
                    for query in queries[:3]
                ]
                search_results_list = await asyncio.gather(*search_tasks)
            
            for results in search_results_list:
                all_results.extend(results)
            
            scrape_tasks = []
            for result in all_results[:2]:
                scrape_tasks.append(self.browser_tool.scrape(result.url))
            
            if scrape_tasks:
                with tracer.trace_tool(state["run_id"], "playwright_scrape", {"urls": [r.url for r in all_results[:2]]}):
                    scraped_contents = await asyncio.gather(*scrape_tasks)
            else:
                scraped_contents = []
            
            summary = await self._synthesize_results(
                task["description"],
                all_results,
                scraped_contents,
                state["run_id"]
            )
            
            self._log_step(state["run_id"], "research_complete", summary[:200])
            
            return summary
    
    async def _extract_search_queries(self, description: str, run_id: str) -> List[str]:
        """
        Extract search queries from task description.
        
        Args:
            description: Task description
            run_id: Run identifier for cost tracking
            
        Returns:
            List of search queries
        """
        llm = self._get_llm(temperature=0.3)
        
        prompt = f"""Extract 1-3 specific search queries from this research task.
Output only the queries, one per line, no numbering or explanations.

Task: {description}

Queries:"""
        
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
        
        queries = [q.strip() for q in response.content.strip().split("\n") if q.strip()]
        
        return queries[:3]
    
    async def _synthesize_results(
        self,
        task_description: str,
        search_results: List,
        scraped_contents: List[str],
        run_id: str
    ) -> str:
        """
        Synthesize research results into structured markdown.
        
        Args:
            task_description: Original task description
            search_results: List of search results
            scraped_contents: List of scraped page contents
            run_id: Run identifier for cost tracking
            
        Returns:
            Markdown formatted research summary
        """
        llm = self._get_llm(temperature=0.5)
        
        results_text = "\n\n".join([
            f"**{r.title}**\n{r.content}\nSource: {r.url}"
            for r in search_results[:5]
        ])
        
        scraped_text = "\n\n---\n\n".join(scraped_contents[:2]) if scraped_contents else "No detailed content scraped."
        
        system_prompt = """You are a research analyst. Synthesize the provided search results and scraped content into a clear, structured markdown summary.

Include:
1. Key findings
2. Important details
3. Citations with [Source: URL] format

Be concise but comprehensive."""
        
        user_prompt = f"""Task: {task_description}

Search Results:
{results_text}

Detailed Content:
{scraped_text}

Provide a structured research summary:"""
        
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
        
        return response.content.strip()
