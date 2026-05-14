from __future__ import annotations

from scripts.verify_stack import build_gate_summary, compute_error_rate, parse_loaded_model_names


def test_compute_error_rate_handles_exact_match() -> None:
    metrics = compute_error_rate("你好世界", "你好世界")

    assert metrics["distance"] == 0
    assert metrics["error_rate"] == 0.0


def test_compute_error_rate_uses_character_tokens_for_chinese_text() -> None:
    metrics = compute_error_rate("你好世界", "你好")

    assert metrics["reference_tokens"] == 4
    assert metrics["distance"] == 2
    assert metrics["error_rate"] == 0.5


def test_parse_loaded_model_names_reads_runtime_snapshot() -> None:
    response = {
        "models": [
            {"name": "gemma4:e4b"},
            {"name": "gemma4:e2b"},
        ]
    }

    assert parse_loaded_model_names(response) == ["gemma4:e4b", "gemma4:e2b"]


def test_build_gate_summary_skips_whisper_when_manifest_missing() -> None:
    report = {
        "python_version": {"available": True},
        "ollama_service": {"available": True},
        "models": {"available": True},
        "json_mode": {"success_rate": 0.95},
        "whisper_wer": {"status": "skipped"},
    }

    summary = build_gate_summary(report)

    assert summary["overall_status"] == "pass"
    assert "whisper_wer" not in summary["checks"]
