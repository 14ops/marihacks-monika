"""Extended tests for Tracer — thread safety, edge cases, and coverage gaps."""

import json
import tempfile
import threading
import time
from pathlib import Path

import pytest

from monika.core.tracing import Span, SpanKind, Tracer


class TestSpanEdgeCases:
    def test_finish_without_start_time(self):
        """Span with zero start_time still computes duration."""
        span = Span(name="test", kind=SpanKind.LLM_CALL, start_time=0.0)
        span.finish()
        assert span.end_time > 0
        assert span.duration_ms > 0

    def test_total_tokens_zero(self):
        span = Span(name="test", kind=SpanKind.LLM_CALL)
        assert span.total_tokens == 0

    def test_span_metadata(self):
        span = Span(
            name="test", kind=SpanKind.TOOL_CALL,
            metadata={"function": "memory_search", "args": {"q": "test"}},
        )
        assert span.metadata["function"] == "memory_search"

    def test_span_error_field(self):
        span = Span(name="test", kind=SpanKind.LLM_CALL)
        assert span.error is None
        span.error = "timeout"
        assert span.error == "timeout"


class TestTracerThreadSafety:
    def test_concurrent_start_end_spans(self):
        """Multiple threads can safely start and end spans."""
        tracer = Tracer(enabled=True)
        errors = []

        def worker(tid):
            try:
                for i in range(20):
                    span = tracer.start_span(
                        f"thread_{tid}_span_{i}",
                        SpanKind.LLM_CALL,
                        agent_name=f"agent_{tid}",
                    )
                    span.input_tokens = tid
                    span.output_tokens = i
                    tracer.end_span(span)
            except Exception as e:
                errors.append(e)

        threads = [threading.Thread(target=worker, args=(t,)) for t in range(5)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()

        assert not errors, f"Thread errors: {errors}"
        assert len(tracer.spans) == 100  # 5 threads * 20 spans
        assert len(tracer._active_spans) == 0  # all finished

    def test_concurrent_clear(self):
        """Clear during active span recording doesn't crash."""
        tracer = Tracer(enabled=True)
        errors = []

        def adder():
            try:
                for _ in range(50):
                    s = tracer.start_span("test", SpanKind.LLM_CALL)
                    tracer.end_span(s)
            except Exception as e:
                errors.append(e)

        def clearer():
            try:
                for _ in range(10):
                    tracer.clear()
                    time.sleep(0.001)
            except Exception as e:
                errors.append(e)

        t1 = threading.Thread(target=adder)
        t2 = threading.Thread(target=clearer)
        t1.start()
        t2.start()
        t1.join()
        t2.join()

        assert not errors


class TestTracerEdgeCases:
    def test_end_span_not_in_active(self):
        """Ending a span that's not in _active_spans doesn't crash."""
        tracer = Tracer(enabled=True)
        span = Span(name="orphan", kind=SpanKind.LLM_CALL, start_time=time.monotonic())
        tracer.end_span(span)
        assert span in tracer.spans

    def test_summary_agents_without_name(self):
        """Spans without agent_name are excluded from per-agent breakdown."""
        tracer = Tracer(enabled=True)
        span = tracer.start_span("anon", SpanKind.TOOL_CALL)
        tracer.end_span(span)
        s = tracer.summary()
        assert s["total_spans"] == 1
        assert len(s["agents"]) == 0

    def test_last_turn_summary_single_pipeline(self):
        """With one pipeline run, returns all spans."""
        tracer = Tracer(enabled=True)
        s1 = tracer.start_span("llm:test", SpanKind.LLM_CALL, agent_name="a")
        s1.input_tokens = 50
        tracer.end_span(s1)
        p = tracer.start_span("pipeline_run", SpanKind.PIPELINE_RUN)
        tracer.end_span(p)

        last = tracer.last_turn_summary()
        assert last["total_input_tokens"] == 50

    def test_last_turn_summary_no_pipeline_spans(self):
        """Without any pipeline spans, falls back to full summary."""
        tracer = Tracer(enabled=True)
        s = tracer.start_span("llm:test", SpanKind.LLM_CALL, agent_name="a")
        s.input_tokens = 42
        tracer.end_span(s)

        last = tracer.last_turn_summary()
        assert last["total_input_tokens"] == 42

    def test_format_summary_empty(self):
        tracer = Tracer(enabled=True)
        assert "no spans" in tracer.format_summary()

    def test_format_summary_custom_dict(self):
        tracer = Tracer(enabled=True)
        text = tracer.format_summary({"total_spans": 0})
        assert "no spans" in text

    def test_export_json_creates_parent_dirs(self):
        """export_json creates nested directories if needed."""
        tracer = Tracer(enabled=True)
        s = tracer.start_span("test", SpanKind.LLM_CALL, agent_name="a", model="m")
        s.input_tokens = 10
        tracer.end_span(s)

        with tempfile.TemporaryDirectory() as tmpdir:
            path = Path(tmpdir) / "nested" / "dir" / "trace.json"
            tracer.export_json(path)
            assert path.exists()
            data = json.loads(path.read_text())
            assert data["summary"]["total_spans"] == 1
            assert data["spans"][0]["model"] == "m"

    def test_export_json_empty_tracer(self):
        tracer = Tracer(enabled=True)
        with tempfile.TemporaryDirectory() as tmpdir:
            path = Path(tmpdir) / "empty.json"
            tracer.export_json(path)
            data = json.loads(path.read_text())
            assert data["summary"]["total_spans"] == 0
            assert data["spans"] == []
