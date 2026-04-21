"""OpenTelemetry setup for distributed tracing and metrics."""
import os
from typing import Optional

from fastapi import FastAPI


class OpenTelemetrySetup:
    """OpenTelemetry configuration and setup."""
    
    def __init__(self):
        """Initialize OpenTelemetry setup."""
        self.enabled = os.getenv("OTEL_ENABLED", "false").lower() == "true"
        self.endpoint = os.getenv("OTEL_EXPORTER_OTLP_ENDPOINT", "http://localhost:4317")
        
        if self.enabled:
            self._initialize()
        else:
            print("[OpenTelemetry] Disabled")
    
    def _initialize(self) -> None:
        """Initialize OpenTelemetry providers."""
        try:
            from opentelemetry import trace, metrics
            from opentelemetry.sdk.trace import TracerProvider
            from opentelemetry.sdk.metrics import MeterProvider
            from opentelemetry.sdk.resources import Resource
            from opentelemetry.exporter.otlp.proto.grpc.trace_exporter import OTLPSpanExporter
            from opentelemetry.exporter.otlp.proto.grpc.metric_exporter import OTLPMetricExporter
            from opentelemetry.sdk.trace.export import BatchSpanProcessor
            from opentelemetry.sdk.metrics.export import PeriodicExportingMetricReader
            
            resource = Resource.create({"service.name": "agentflow"})
            
            # Trace provider
            trace_provider = TracerProvider(resource=resource)
            span_exporter = OTLPSpanExporter(endpoint=self.endpoint)
            trace_provider.add_span_processor(BatchSpanProcessor(span_exporter))
            trace.set_tracer_provider(trace_provider)
            
            # Meter provider
            metric_reader = PeriodicExportingMetricReader(
                OTLPMetricExporter(endpoint=self.endpoint)
            )
            meter_provider = MeterProvider(
                resource=resource,
                metric_readers=[metric_reader]
            )
            metrics.set_meter_provider(meter_provider)
            
            self.tracer = trace.get_tracer("agentflow")
            self.meter = metrics.get_meter("agentflow")
            
            # Create custom meters
            self.agent_run_duration = self.meter.create_histogram(
                "agent_run_duration",
                description="Duration of agent runs in seconds",
                unit="s"
            )
            
            self.agent_run_total = self.meter.create_counter(
                "agent_run_total",
                description="Total number of agent runs by status"
            )
            
            self.llm_tokens_used = self.meter.create_counter(
                "llm_tokens_used",
                description="Total LLM tokens used by model and agent type"
            )
            
            self.llm_cost_usd = self.meter.create_counter(
                "llm_cost_usd",
                description="Total LLM cost in USD by model"
            )
            
            self.active_websocket_connections = self.meter.create_up_down_counter(
                "active_websocket_connections",
                description="Number of active WebSocket connections"
            )
            
            print("[OpenTelemetry] Initialized successfully")
            
        except ImportError:
            print("[OpenTelemetry] Packages not installed")
            self.enabled = False
        except Exception as e:
            print(f"[OpenTelemetry] Failed to initialize: {e}")
            self.enabled = False
    
    def setup_otel(self, app: FastAPI) -> None:
        """
        Add OpenTelemetry instrumentation to FastAPI app.
        
        Args:
            app: FastAPI application
        """
        if not self.enabled:
            return
        
        try:
            from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor
            
            FastAPIInstrumentor.instrument_app(app)
            print("[OpenTelemetry] FastAPI instrumentation added")
            
        except ImportError:
            print("[OpenTelemetry] FastAPI instrumentation not available")
        except Exception as e:
            print(f"[OpenTelemetry] Failed to instrument FastAPI: {e}")


otel_setup = OpenTelemetrySetup()
