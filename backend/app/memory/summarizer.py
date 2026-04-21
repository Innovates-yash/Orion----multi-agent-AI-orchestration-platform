"""Memory summarizer for managing context limits."""
from langchain_openai import ChatOpenAI
from langchain_core.messages import SystemMessage, HumanMessage

from app.memory.short_term import ShortTermMemory


class MemorySummarizer:
    """Summarizes conversation history when context limit is reached."""
    
    TOKEN_LIMIT = 3000
    
    def __init__(self):
        """Initialize memory summarizer."""
        self.llm = ChatOpenAI(model="gpt-4o-mini", temperature=0.3)
    
    async def maybe_summarize(
        self,
        run_id: str,
        short_term: ShortTermMemory
    ) -> None:
        """
        Check token count and summarize if needed.
        
        Args:
            run_id: Run identifier
            short_term: Short-term memory instance
        """
        token_count = await short_term.get_token_count(run_id)
        
        if token_count < self.TOKEN_LIMIT:
            return
        
        history = await short_term.get_history(run_id)
        
        if not history:
            return
        
        history_text = "\n".join([
            f"{msg.role}: {msg.content}"
            for msg in history
        ])
        
        system_prompt = """You are a conversation summarizer.

Summarize this conversation history concisely, preserving:
- Key facts and decisions
- Important context
- Action items
- Critical information

Be brief but comprehensive."""
        
        user_prompt = f"""Summarize this conversation:

{history_text}

Summary:"""
        
        messages = [
            SystemMessage(content=system_prompt),
            HumanMessage(content=user_prompt)
        ]
        
        try:
            response = await self.llm.ainvoke(messages)
            summary = response.content.strip()
            
            await short_term.clear(run_id)
            
            await short_term.add_message(
                run_id,
                "system",
                f"Previous conversation summary: {summary}"
            )
            
            print(f"[Summarizer] Summarized {len(history)} messages for run {run_id}")
            
        except Exception as e:
            print(f"[Summarizer] Error summarizing: {e}")
    
    async def summarize_run_to_long_term(
        self,
        run_id: str,
        workspace_id: str,
        goal: str,
        final_output: str
    ) -> str:
        """
        Create a summary of completed run for long-term storage.
        
        Args:
            run_id: Run identifier
            workspace_id: Workspace identifier
            goal: Original goal
            final_output: Final output from run
            
        Returns:
            Summary text
        """
        system_prompt = """You are a run summarizer.

Create a concise summary of this agent run that captures:
- The goal
- Key actions taken
- Important results
- Lessons learned

Format as a brief paragraph."""
        
        user_prompt = f"""Summarize this agent run:

Goal: {goal}

Output:
{final_output[:1000]}

Summary:"""
        
        messages = [
            SystemMessage(content=system_prompt),
            HumanMessage(content=user_prompt)
        ]
        
        try:
            response = await self.llm.ainvoke(messages)
            summary = response.content.strip()
            
            print(f"[Summarizer] Created run summary for {run_id}")
            return summary
            
        except Exception as e:
            print(f"[Summarizer] Error creating run summary: {e}")
            return f"Run completed: {goal}"
