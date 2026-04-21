"""Prometheus metrics endpoint."""
from fastapi import APIRouter, Response
from prometheus_client import (
    Counter,
    Histogram,
    Gauge,
    generate_latest,
    CONTENT_TYPE_LATEST,
    CollectorRegistry
)

router = APIRouter()

# Create a custom registry
registry = CollectorRegistry()

# Define metrics
agent_run_duration = Histogram(
    'agent_run_duration',
    'Duration of agent runs in seconds',
    ['status', 'workspace_id'],
    registry=registry
)

agent_run_total = Counter(
    'agent_run_total',
    'Total number of agent runs by status',
    ['status', 'workspace_id'],
    registry=registry
)

llm_tokens_used = Counter(
    'llm_tokens_used',
    'Total LLM tokens used by model and agent type',
    ['model', 'agent_type', 'workspace_id'],
    registry=registry
)

llm_cost_usd = Counter(
    'llm_cost_usd',
    'Total LLM cost in USD by model',
    ['model', 'workspace_id'],
    registry=registry
)

active_websocket_connections = Gauge(
    'active_websocket_connections',
    'Number of active WebSocket connections',
    ['workspace_id'],
    registry=registry
)


@router.get("/metrics")
async def metrics() -> Response:
    """
    Expose Prometheus metrics.
    
    Returns:
        Prometheus metrics in text format
    """
    metrics_output = generate_latest(registry)
    
    return Response(
        content=metrics_output,
        media_type=CONTENT_TYPE_LATEST
    )
