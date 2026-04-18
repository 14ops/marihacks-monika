"""Tests for the Swarm Tracer."""

import json
import tempfile
import time
from pathlib import Path

from monika.core.tracing import Span, SpanKind, Tracer


class TestSpan:
    def test_finish_computes_duration(self):
        span = Span(name="test", kind=SpanKind.LLM_CALL, start_time=time.monotonic())
        time.sleep(0.01)
        span.finish()
        assert span.duration_ms > 0
        assert span.end_time > span.start_time

    def test_total_tokens(self):
        span = Span(name="test", kind=SpanKind.LLM_CALL, input_tokens=100, output_tokens=50)
        assert span.total_tokens == 150


class TestTracer:
    def test_start_and_end_span(self):
        tracer = Tracer(enabled=True)
        span = tracer.start_span("test_call", SpanKind.LLM_CALL, agent_name="monika")
        assert span in tracer._active_spans
        tracer.end_span(span)
        assert span not in tracer._active_spans
        assert span in tracer.spans
        assert span.duration_ms >= 0

    def test_disabled_tracer_still_returns_spans(self):
        tracer = Tracer(enabled=False)
        span = tracer.start_span("test", SpanKind.LLM_CALL)
        tracer.end_span(span)
        # Disabled tracer doesn't record spans
        assert len(tracer.spans) == 0

    def test_summary_empty(self):
        tracer = Tracer(enabled=True)
        s = tracer.summary()
        assert s["total_spans"] == 0

    def test_summary_with_spans(self):
        tracer = Tracer(enabled=True)

        # Simulate an LLM call
        span1 = tracer.start_span("llm:emotion", SpanKind.LLM_CALL, agent_name="emotion_classifier", model="phi3:mini")
        span1.input_tokens = 200
        span1.output_tokens = 50
        tracer.end_span(span1)

        # Simulate another LLM call
        span2 = tracer.start_span("llm:persona", SpanKind.LLM_CALL, agent_name="monika_persona", model="llama3.1:8b")
        span2.input_tokens = 500
        span2.output_tokens = 150
        tracer.end_span(span2)

        # Simulate a tool call
        span3 = tracer.start_span("tool:memory_search", SpanKind.TOOL_CALL, agent_name="monika_persona")
        tracer.end_span(span3)

        s = tracer.summary()
        assert s["total_spans"] == 3
        assert s["total_input_tokens"] == 700
        assert s["total_output_tokens"] == 200
        assert s["total_tokens"] == 900
        assert "emotion_classifier" in s["agents"]
        assert "monika_persona" in s["agents"]
        assert s["agents"]["monika_persona"]["calls"] == 2
        assert s["span_kinds"]["llm_call"] == 2
        assert s["span_kinds"]["tool_call"] == 1

    def test_last_turn_summary(self):
        tracer = Tracer(enabled=True)

        # First pipeline run
        p1 = tracer.start_span("pipeline_run", SpanKind.PIPELINE_RUN)
        s1 = tracer.start_span("llm:old", SpanKind.LLM_CALL, agent_name="old")
        s1.input_tokens = 100
        tracer.end_span(s1)
        tracer.end_span(p1)

        # Second pipeline run
        p2 = tracer.start_span("pipeline_run", SpanKind.PIPELINE_RUN)
        s2 = tracer.start_span("llm:new", SpanKind.LLM_CALL, agent_name="new")
        s2.input_tokens = 300
        tracer.end_span(s2)
        tracer.end_span(p2)

        last = tracer.last_turn_summary()
        # Should only include spans from the last pipeline run
        assert last["total_input_tokens"] == 300
        assert "new" in last["agents"]

    def test_format_summary(self):
        tracer = Tracer(enabled=True)
        span = tracer.start_span("llm:test", SpanKind.LLM_CALL, agent_name="test_agent", model="test")
        span.input_tokens = 100
        span.output_tokens = 50
        tracer.end_span(span)

        text = tracer.format_summary()
        assert "tokens: 150" in text
        assert "test_agent" in text

    def test_export_json(self):
        tracer = Tracer(enabled=True)
        span = tracer.start_span("llm:test", SpanKind.LLM_CALL, agent_name="agent1", model="model1")
        span.input_tokens = 42
        span.output_tokens = 13
        tracer.end_span(span)

        with tempfile.TemporaryDirectory() as tmpdir:
            path = Path(tmpdir) / "trace.json"
            tracer.export_json(path)

            assert path.exists()
            data = json.loads(path.read_text())
            assert data["summary"]["total_tokens"] == 55
            assert len(data["spans"]) == 1
            assert data["spans"][0]["agent_name"] == "agent1"

    def test_clear(self):
        tracer = Tracer(enabled=True)
        span = tracer.start_span("test", SpanKind.LLM_CALL)
        tracer.end_span(span)
        assert len(tracer.spans) == 1

        tracer.clear()
        assert len(tracer.spans) == 0

    def test_error_recording(self):
        tracer = Tracer(enabled=True)
        span = tracer.start_span("llm:fail", SpanKind.LLM_CALL, agent_name="failing")
        span.error = "Connection refused"
        tracer.end_span(span)

        s = tracer.summary()
        assert s["agents"]["failing"]["errors"] == 1
