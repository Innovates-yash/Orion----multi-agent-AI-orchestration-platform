"""Cost tracking for LLM usage."""
from dataclasses import dataclass
from typing import Dict

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.db.agent_run import AgentRun


# Pricing per 1M tokens (as of 2024)
MODEL_PRICING = {
    "gpt-4o": {"input": 5.00, "output": 15.00},
    "gpt-4o-mini": {"input": 0.15, "output": 0.60},
    "gpt-4-turbo": {"input": 10.00, "output": 30.00},
    "gpt-4": {"input": 30.00, "output": 60.00},
    "gpt-3.5-turbo": {"input": 0.50, "output": 1.50},
    "claude-3-5-sonnet": {"input": 3.00, "output": 15.00},
    "claude-3-opus": {"input": 15.00, "output": 75.00},
    "claude-3-sonnet": {"input": 3.00, "output": 15.00},
    "claude-3-haiku": {"input": 0.25, "output": 1.25},
    "text-embedding-3-small": {"input": 0.02, "output": 0},
    "text-embedding-3-large": {"input": 0.13, "output": 0},
}


@dataclass
class CostBreakdown:
    """Cost breakdown for a run."""
    
    total_cost_usd: float
    total_tokens: int
    cost_by_model: Dict[str, float]
    cost_by_agent: Dict[str, float]


class CostTracker:
    """Tracker for LLM usage costs."""
    
    @staticmethod
    def calculate_cost(model: str, prompt_tokens: int, completion_tokens: int) -> float:
        """
        Calculate cost for LLM usage.
        
        Args:
            model: Model name
            prompt_tokens: Input tokens
            completion_tokens: Output tokens
            
        Returns:
            Cost in USD
        """
        pricing = MODEL_PRICING.get(model)
        
        if not pricing:
            print(f"[CostTracker] Unknown model: {model}, returning $0")
            return 0.0
        
        input_cost = (prompt_tokens / 1_000_000) * pricing["input"]
        output_cost = (completion_tokens / 1_000_000) * pricing["output"]
        
        total_cost = input_cost + output_cost
        
        return round(total_cost, 6)
    
    @staticmethod
    async def record_cost(
        db: AsyncSession,
        run_id: str,
        model: str,
        prompt_tokens: int,
        completion_tokens: int
    ) -> float:
        """
        Record cost for a run.
        
        Args:
            db: Database session
            run_id: Run identifier
            model: Model name
            prompt_tokens: Input tokens
            completion_tokens: Output tokens
            
        Returns:
            Cost in USD
        """
        cost = CostTracker.calculate_cost(model, prompt_tokens, completion_tokens)
        total_tokens = prompt_tokens + completion_tokens
        
        result = await db.execute(
            select(AgentRun).where(AgentRun.id == run_id)
        )
        run = result.scalar_one_or_none()
        
        if run:
            run.total_cost_usd += cost
            run.total_tokens_used += total_tokens
            await db.flush()
        
        print(f"[CostTracker] Run {run_id}: +${cost:.6f} ({total_tokens} tokens, {model})")
        
        return cost
    
    @staticmethod
    async def get_run_cost_breakdown(
        db: AsyncSession,
        run_id: str
    ) -> CostBreakdown:
        """
        Get detailed cost breakdown for a run.
        
        Args:
            db: Database session
            run_id: Run identifier
            
        Returns:
            Cost breakdown
        """
        result = await db.execute(
            select(AgentRun).where(AgentRun.id == run_id)
        )
        run = result.scalar_one_or_none()
        
        if not run:
            return CostBreakdown(
                total_cost_usd=0.0,
                total_tokens=0,
                cost_by_model={},
                cost_by_agent={}
            )
        
        # Simplified breakdown (detailed tracking would require per-call logging)
        return CostBreakdown(
            total_cost_usd=run.total_cost_usd,
            total_tokens=run.total_tokens_used,
            cost_by_model={"gpt-4o": run.total_cost_usd},  # Simplified
            cost_by_agent={"total": run.total_cost_usd}  # Simplified
        )


cost_tracker = CostTracker()
