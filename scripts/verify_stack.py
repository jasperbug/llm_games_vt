from __future__ import annotations

import argparse
import importlib.util
import json
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any
from urllib.error import URLError
from urllib.request import Request, urlopen


def check_import(name: str) -> dict:
    return {"name": name, "available": importlib.util.find_spec(name) is not None}


def check_python_version(min_version: tuple[int, int] = (3, 11)) -> dict:
    current = sys.version_info
    ok = (current.major, current.minor) >= min_version
    return {
        "required": f"{min_version[0]}.{min_version[1]}+",
        "current": f"{current.major}.{current.minor}.{current.micro}",
        "available": ok,
    }


def _build_status(passed: bool, skipped: bool = False) -> str:
    if skipped:
        return "skipped"
    return "pass" if passed else "fail"


def _post_json(base_url: str, endpoint: str, payload: dict[str, Any], timeout: int = 60) -> Any:
    data = json.dumps(payload).encode("utf-8")
    request = Request(
        f"{base_url.rstrip('/')}{endpoint}",
        data=data,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urlopen(request, timeout=timeout) as response:
        return json.loads(response.read().decode("utf-8"))


def _get_json(base_url: str, endpoint: str, timeout: int = 15) -> Any:
    request = Request(f"{base_url.rstrip('/')}{endpoint}", method="GET")
    with urlopen(request, timeout=timeout) as response:
        return json.loads(response.read().decode("utf-8"))


def check_ollama_service(base_url: str) -> dict:
    try:
        tags = _get_json(base_url, "/api/tags")
        return {
            "available": True,
            "status": "pass",
            "model_count": len(tags.get("models", [])) if isinstance(tags, dict) else 0,
        }
    except URLError as error:
        return {
            "available": False,
            "status": "fail",
            "reason": f"Unable to reach Ollama at {base_url}: {error}",
        }
    except Exception as error:  # pragma: no cover - network/runtime dependent
        return {
            "available": False,
            "status": "fail",
            "reason": str(error),
        }


def get_installed_models(base_url: str) -> list[str]:
    response = _get_json(base_url, "/api/tags")
    models = response.get("models", []) if isinstance(response, dict) else []
    names = []
    for model in models:
        if isinstance(model, dict) and model.get("name"):
            names.append(model["name"])
    return names


def warm_model(base_url: str, model_name: str, keep_alive: str = "10m") -> dict:
    try:
        return _post_json(
            base_url,
            "/api/chat",
            {
                "model": model_name,
                "messages": [{"role": "user", "content": "ping"}],
                "stream": False,
                "keep_alive": keep_alive,
                "think": False,
                "options": {"temperature": 0.0, "num_predict": 8},
            },
            timeout=120,
        )
    except Exception as error:  # pragma: no cover - runtime dependent
        return {"error": str(error)}


def get_loaded_models(base_url: str) -> dict:
    try:
        return _get_json(base_url, "/api/ps")
    except Exception as error:  # pragma: no cover - runtime dependent
        return {"models": [], "error": str(error)}


def parse_loaded_model_names(ps_response: dict) -> list[str]:
    names = []
    for model in ps_response.get("models", []) if isinstance(ps_response, dict) else []:
        if isinstance(model, dict) and model.get("name"):
            names.append(model["name"])
    return names


def check_ollama_models(base_url: str, required_models: list[str], warm: bool = True) -> dict:
    try:
        installed_models = get_installed_models(base_url)
    except Exception as error:
        return {
            "available": False,
            "status": "fail",
            "reason": str(error),
            "installed_models": [],
            "missing": required_models,
        }

    missing = [model for model in required_models if model not in installed_models]
    warmup_results = {}
    if warm and not missing:
        for model in required_models:
            warmup_results[model] = warm_model(base_url, model)

    ps_response = get_loaded_models(base_url)
    loaded_models = parse_loaded_model_names(ps_response)
    loaded_required = [model for model in required_models if model in loaded_models]

    return {
        "available": not missing,
        "status": _build_status(not missing),
        "installed_models": installed_models,
        "missing": missing,
        "warmup_results": warmup_results,
        "loaded_models": loaded_models,
        "loaded_required_models": loaded_required,
        "runtime_snapshot": ps_response,
    }


def check_json_mode(base_url: str, model_name: str, attempts: int) -> dict:
    service = check_ollama_service(base_url)
    if not service["available"]:
        return {
            "available": False,
            "status": "fail",
            "reason": service["reason"],
        }

    successes = 0
    failures = []
    for index in range(attempts):
        try:
            response = _post_json(
                base_url,
                "/api/chat",
                {
                    "model": model_name,
                    "messages": [
                        {
                            "role": "user",
                            "content": "Return exactly this JSON object and nothing else: {\"ok\": true, \"index\": 1}",
                        }
                    ],
                    "stream": False,
                    "format": "json",
                    "think": False,
                    "options": {"temperature": 0.0, "num_predict": 32},
                },
            )
            content = response["message"]["content"]
            parsed = json.loads(content)
            if isinstance(parsed, dict) and "ok" in parsed:
                successes += 1
        except Exception as error:  # pragma: no cover - depends on local service
            failures.append(str(error))

    return {
        "available": True,
        "status": _build_status((successes / attempts if attempts else 0.0) >= 0.9),
        "attempts": attempts,
        "successes": successes,
        "success_rate": successes / attempts if attempts else 0.0,
        "failures": failures,
    }


def normalize_reference_text(text: str) -> str:
    return "".join(text.split()).strip()


def tokenize_for_error_rate(text: str) -> list[str]:
    normalized = normalize_reference_text(text)
    if not normalized:
        return []
    if " " in text.strip():
        return [token for token in text.split() if token]
    return list(normalized)


def levenshtein_distance(left: list[str], right: list[str]) -> int:
    if not left:
        return len(right)
    if not right:
        return len(left)

    previous = list(range(len(right) + 1))
    for i, left_item in enumerate(left, start=1):
        current = [i]
        for j, right_item in enumerate(right, start=1):
            insertion = current[j - 1] + 1
            deletion = previous[j] + 1
            substitution = previous[j - 1] + (0 if left_item == right_item else 1)
            current.append(min(insertion, deletion, substitution))
        previous = current
    return previous[-1]


def compute_error_rate(reference: str, hypothesis: str) -> dict:
    reference_tokens = tokenize_for_error_rate(reference)
    hypothesis_tokens = tokenize_for_error_rate(hypothesis)
    distance = levenshtein_distance(reference_tokens, hypothesis_tokens)
    denominator = max(1, len(reference_tokens))
    return {
        "reference_tokens": len(reference_tokens),
        "hypothesis_tokens": len(hypothesis_tokens),
        "distance": distance,
        "error_rate": distance / denominator,
    }


def _load_reference_manifest(path: Path) -> list[dict]:
    suffix = path.suffix.lower()
    if suffix == ".json":
        data = json.loads(path.read_text(encoding="utf-8"))
        if isinstance(data, dict):
            return data.get("samples", [])
        return data
    if suffix == ".jsonl":
        return [
            json.loads(line)
            for line in path.read_text(encoding="utf-8").splitlines()
            if line.strip()
        ]
    raise ValueError("Manifest must be .json or .jsonl.")


def check_whisper_wer(
    manifest_path: str | None,
    *,
    model_name: str,
    threshold: float,
    sample_limit: int = 20,
) -> dict:
    if not manifest_path:
        return {
            "available": False,
            "status": "skipped",
            "reason": "No reference manifest provided.",
        }

    if importlib.util.find_spec("faster_whisper") is None:
        return {
            "available": False,
            "status": "fail",
            "reason": "faster-whisper package not installed.",
        }

    from faster_whisper import WhisperModel

    path = Path(manifest_path)
    if not path.exists():
        return {
            "available": False,
            "status": "fail",
            "reason": f"Manifest not found: {path}",
        }

    samples = _load_reference_manifest(path)[:sample_limit]
    model = WhisperModel(model_name, device="auto", compute_type="int8")
    details = []
    total_distance = 0
    total_reference_tokens = 0

    for sample in samples:
        audio_path = Path(sample["audio_path"])
        reference = sample["reference_text"]
        if not audio_path.is_absolute():
            audio_path = (path.parent / audio_path).resolve()
        segments, _ = model.transcribe(str(audio_path), language="zh")
        transcript = "".join(segment.text.strip() for segment in segments).strip()
        metrics = compute_error_rate(reference, transcript)
        total_distance += metrics["distance"]
        total_reference_tokens += metrics["reference_tokens"]
        details.append(
            {
                "audio_path": str(audio_path),
                "reference_text": reference,
                "transcript": transcript,
                "error_rate": metrics["error_rate"],
            }
        )

    aggregate_error_rate = total_distance / max(1, total_reference_tokens)
    return {
        "available": True,
        "status": _build_status(aggregate_error_rate <= threshold),
        "model": model_name,
        "sample_count": len(details),
        "error_rate": aggregate_error_rate,
        "threshold": threshold,
        "details": details,
    }


def build_gate_summary(report: dict) -> dict:
    checks = {
        "python_version": report["python_version"]["available"],
        "ollama_service": report["ollama_service"]["available"],
        "required_models": report["models"]["available"],
        "json_mode": report["json_mode"].get("success_rate", 0.0) >= 0.9,
    }

    whisper = report["whisper_wer"]
    if whisper["status"] != "skipped":
        checks["whisper_wer"] = whisper["status"] == "pass"

    overall = all(checks.values())
    return {"overall_status": _build_status(overall), "checks": checks}


def main() -> None:
    parser = argparse.ArgumentParser(description="Week 0 stack verification.")
    parser.add_argument("--json-attempts", type=int, default=20)
    parser.add_argument("--model", default="gemma4:e4b")
    parser.add_argument("--base-url", default="http://127.0.0.1:11434")
    parser.add_argument("--wer-manifest", default=None)
    parser.add_argument("--whisper-model", default="large-v3")
    parser.add_argument("--wer-threshold", type=float, default=0.15)
    args = parser.parse_args()

    project_root = Path(__file__).resolve().parents[1]
    report = {
        "project_root": str(project_root),
        "python_version": check_python_version(),
        "imports": [
            check_import("ollama"),
            check_import("numpy"),
            check_import("yaml"),
            check_import("rich"),
            check_import("faster_whisper"),
            check_import("sounddevice"),
            check_import("soundfile"),
        ],
        "ollama_service": check_ollama_service(args.base_url),
        "models": check_ollama_models(args.base_url, ["gemma4:e4b", "gemma4:e2b"]),
        "json_mode": check_json_mode(args.base_url, args.model, args.json_attempts),
        "whisper_wer": check_whisper_wer(
            args.wer_manifest,
            model_name=args.whisper_model,
            threshold=args.wer_threshold,
        ),
    }
    report["gate_summary"] = build_gate_summary(report)

    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
