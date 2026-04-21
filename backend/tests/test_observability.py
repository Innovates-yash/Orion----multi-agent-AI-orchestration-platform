"""Tests for observability features."""
import pytest
from datetime import datetime, timedelta
from unittest.mock import Mock, patch, AsyncMock

from app.observability.cost_tracker import CostTracker, cost_tracker
from app.observability.audit_log import AuditLogger, audit_logger
from app.observability.langsmith_tracer import AgentFlowTracer
from app.models.db.agent_run import AgentRun
from app.models.db.audit_log import AuditLog


@pytest.mark.asyncio
async def test_cost_calculation():
    """Test LLM cost calculation."""
    # GPT-4o pricing: $5/1M input, $15/1M output
    cost = CostTracker.calculate_cost("gpt-4o", 1000, 500)
    
    expected_input = (1000 / 1_000_000) * 5.00
    expected_output = (500 / 1_000_000) * 15.00
    expected_total = expected_input + expected_output
    
    assert cost == pytest.approx(expected_total, rel=1e-6)
    assert cost == pytest.approx(0.0125, rel=1e-6)


@pytest.mark.asyncio
async def test_cost_tracking_unknown_model():
    """Test cost tracking with unknown model."""
    cost = CostTracker.calculate_cost("unknown-model", 1000, 500)
    
    assert cost == 0.0


@pytest.mark.asyncio
async def test_record_cost(db_session):
    """Test recording cost to database."""
    # Create a test run
    run = AgentRun(
        id="test-run-123",
        workspace_id="workspace-1",
        goal="Test goal",
        status="running",
        total_cost_usd=0.0,
        total_tokens_used=0
    )
    db_session.add(run)
    await db_session.flush()
    
    # Record cost
    cost = await cost_tracker.record_cost(
        db=db_session,
        run_id="test-run-123",
        model="gpt-4o",
        prompt_tokens=1000,
        completion_tokens=500
    )
    
    await db_session.refresh(run)
    
    assert cost > 0
    assert run.total_cost_usd == cost
    assert run.total_tokens_used == 1500


@pytest.mark.asyncio
async def test_audit_logging(db_session):
    """Test audit log creation."""
    await audit_logger.log(
        db=db_session,
        workspace_id="workspace-1",
        user_id="user-1",
        action="run.created",
        resource_type="agent_run",
        resource_id="run-123",
        details={"goal": "Test goal"},
        ip_address="192.168.1.1"
    )
    
    await db_session.flush()
    
    # Query audit log
    from sqlalchemy import select
    result = await db_session.execute(
        select(AuditLog).where(AuditLog.resource_id == "run-123")
    )
    log = result.scalar_one()
    
    assert log.workspace_id == "workspace-1"
    assert log.user_id == "user-1"
    assert log.action == "run.created"
    assert log.resource_type == "agent_run"
    assert log.details["goal"] == "Test goal"
    assert log.ip_address == "192.168.1.1"


@pytest.mark.asyncio
async def test_audit_log_export(db_session):
    """Test audit log CSV export."""
    # Create multiple audit logs
    for i in range(3):
        await audit_logger.log(
            db=db_session,
            workspace_id="workspace-1",
            user_id=f"user-{i}",
            action=f"action-{i}",
            resource_type="test",
            resource_id=f"resource-{i}",
            details={"index": i},
            ip_address="127.0.0.1"
        )
    
    await db_session.flush()
    
    # Export CSV
    start_date = datetime.utcnow() - timedelta(hours=1)
    end_date = datetime.utcnow() + timedelta(hours=1)
    
    csv_content = await audit_logger.export_csv(
        db=db_session,
        workspace_id="workspace-1",
        start_date=start_date,
        end_date=end_date
    )
    
    assert "ID,Timestamp,User ID,Action,Resource Type" in csv_content
    assert "action-0" in csv_content
    assert "action-1" in csv_content
    assert "action-2" in csv_content


@pytest.mark.asyncio
async def test_langsmith_tracer_disabled():
    """Test LangSmith tracer when disabled."""
    with patch.dict('os.environ', {'LANGCHAIN_TRACING_V2': 'false'}):
        tracer = AgentFlowTracer()
        
        assert not tracer.tracing_enabled
        
        # Should not raise errors when disabled
        with tracer.trace_run("run-1", "test goal", "workspace-1"):
            pass
        
        with tracer.trace_agent("run-1", "research", "task-1"):
            pass
        
        with tracer.trace_tool("run-1", "web_search", {"query": "test"}):
            pass


@pytest.mark.asyncio
async def test_langsmith_tracer_enabled():
    """Test LangSmith tracer when enabled."""
    with patch.dict('os.environ', {
        'LANGCHAIN_TRACING_V2': 'true',
        'LANGCHAIN_API_KEY': 'test-key',
        'LANGCHAIN_PROJECT': 'test-project'
    }):
        with patch('app.observability.langsmith_tracer.Client'):
            tracer = AgentFlowTracer()
            
            assert tracer.tracing_enabled
            assert tracer.project == 'test-project'
            
            # Test context managers
            with tracer.trace_run("run-1", "test goal", "workspace-1") as ctx:
                assert ctx is not None
            
            with tracer.trace_agent("run-1", "research", "task-1") as ctx:
                assert ctx is not None
            
            with tracer.trace_tool("run-1", "web_search", {"query": "test"}) as ctx:
                assert ctx is not None


@pytest.mark.asyncio
async def test_cost_breakdown(db_session):
    """Test getting cost breakdown for a run."""
    # Create a test run with costs
    run = AgentRun(
        id="test-run-456",
        workspace_id="workspace-1",
        goal="Test goal",
        status="completed",
        total_cost_usd=0.05,
        total_tokens_used=5000
    )
    db_session.add(run)
    await db_session.flush()
    
    # Get breakdown
    breakdown = await cost_tracker.get_run_cost_breakdown(
        db=db_session,
        run_id="test-run-456"
    )
    
    assert breakdown.total_cost_usd == 0.05
    assert breakdown.total_tokens == 5000
    assert "gpt-4o" in breakdown.cost_by_model
    assert "total" in breakdown.cost_by_agent


@pytest.mark.asyncio
async def test_multiple_model_costs():
    """Test cost calculation for multiple models."""
    models_and_costs = [
        ("gpt-4o", 1000, 500),
        ("gpt-4o-mini", 1000, 500),
        ("gpt-3.5-turbo", 1000, 500),
        ("claude-3-5-sonnet", 1000, 500),
    ]
    
    for model, prompt_tokens, completion_tokens in models_and_costs:
        cost = CostTracker.calculate_cost(model, prompt_tokens, completion_tokens)
        assert cost > 0
        print(f"{model}: ${cost:.6f}")
