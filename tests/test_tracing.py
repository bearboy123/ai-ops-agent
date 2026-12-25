from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import SimpleSpanProcessor
from opentelemetry.sdk.trace.export.in_memory_span_exporter import InMemorySpanExporter

from aiops.telemetry.tracing import trace_agent_step, trace_tool_call


def test_tracing_records_tool_and_token_attributes() -> None:
    exporter = InMemorySpanExporter()
    provider = TracerProvider()
    provider.add_span_processor(SimpleSpanProcessor(exporter))
    tracer = provider.get_tracer("test-aiops")

    with trace_agent_step(1, "llm", llm_tokens=150, tracer=tracer), trace_tool_call(
        "prom_query", tracer=tracer
    ):
        pass

    spans = exporter.get_finished_spans()
    assert len(spans) == 2

    by_name = {span.name: span for span in spans}
    assert "agent.step.llm" in by_name
    assert "tool.prom_query" in by_name

    llm_attrs = dict(by_name["agent.step.llm"].attributes or {})
    assert llm_attrs["agent.step"] == 1
    assert llm_attrs["agent.step.kind"] == "llm"
    assert llm_attrs["llm.tokens"] == 150

    tool_attrs = dict(by_name["tool.prom_query"].attributes or {})
    assert tool_attrs["tool.name"] == "prom_query"
