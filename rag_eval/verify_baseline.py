"""Offline consistency audit for a frozen RAG baseline run."""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
from pathlib import Path
import sys

from rag_eval.baseline_report import metric_value, summarize_group
from rag_eval.baseline_state import RAGAS_METRICS, local_directory, validate_run
from rag_eval.evaluate_project import BASE, load_dataset, source_manifest
from rag_eval.text_metrics import ROUGE_TYPES, score_rouge


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def same_number(actual, expected) -> bool:
    if actual is None or expected is None:
        return actual is expected
    return math.isclose(float(actual), float(expected), rel_tol=1e-12, abs_tol=1e-12)


def same_tree(actual, expected, path="root"):
    """Return stable mismatch paths while allowing insignificant float formatting."""
    mismatches = []
    if isinstance(expected, dict):
        if not isinstance(actual, dict) or actual.keys() != expected.keys():
            return [path]
        for key in expected:
            mismatches.extend(same_tree(actual[key], expected[key], f"{path}.{key}"))
    elif isinstance(expected, list):
        if not isinstance(actual, list) or len(actual) != len(expected):
            return [path]
        for index, (left, right) in enumerate(zip(actual, expected)):
            mismatches.extend(same_tree(left, right, f"{path}[{index}]"))
    elif isinstance(expected, (int, float)) and not isinstance(expected, bool):
        if not same_number(actual, expected):
            mismatches.append(path)
    elif actual != expected:
        mismatches.append(path)
    return mismatches


def load_source_snapshots(values: list[str]) -> dict[str, Path]:
    snapshots = {}
    for value in values:
        if "=" not in value:
            raise ValueError("Cada snapshot debe usar RUTA_DEL_CODIGO=RUTA_DEL_ARCHIVO")
        code_path, snapshot_path = value.split("=", 1)
        if not code_path or not snapshot_path or code_path in snapshots:
            raise ValueError("Snapshot de fuente inválido o duplicado")
        snapshots[code_path] = (BASE.parent / snapshot_path).resolve()
    return snapshots


def verify(run_path: Path, source_snapshots: dict[str, Path]) -> dict:
    directory = local_directory(run_path)
    payload = json.loads((directory / "results.json").read_text(encoding="utf-8"))
    stored_summary = json.loads((directory / "summary.json").read_text(encoding="utf-8"))
    report = (directory / "report.md").read_text(encoding="utf-8")
    rows = payload["results"]
    metadata = payload["metadata"]
    config = metadata["generation_config"]
    _, samples, dataset_hash = load_dataset(BASE / "dataset_project.json")
    checks = []

    def record(name, passed, details=None):
        checks.append({"check": name, "status": "PASS" if passed else "FAIL", "details": details or {}})

    validate_run(payload)
    expected_ids = [sample["id"] for sample in samples]
    actual_ids = [row["id"] for row in rows]
    record("dataset_hash", dataset_hash == config["dataset_sha256"],
           {"expected": config["dataset_sha256"], "actual": dataset_hash})
    record("ids_unique_and_complete", len(actual_ids) == len(set(actual_ids)) and actual_ids == expected_ids,
           {"expected_count": len(expected_ids), "actual_count": len(actual_ids)})

    current_sources = source_manifest()
    source_status = {}
    for code_path, expected_hash in config["source_sha256"].items():
        current_hash = current_sources.get(code_path)
        if current_hash == expected_hash:
            source_status[code_path] = "current_source_matches"
            continue
        snapshot_path = source_snapshots.get(code_path)
        snapshot_hash = sha256(snapshot_path) if snapshot_path and snapshot_path.is_file() else None
        source_status[code_path] = "frozen_snapshot_matches" if snapshot_hash == expected_hash else "mismatch"
    record("retrieval_source_hashes", all(value != "mismatch" for value in source_status.values()), source_status)

    expected_runner = config.get("runner_sha256", {})
    runner_status = {name: sha256(BASE / name) == value for name, value in expected_runner.items()}
    record("runner_hashes", bool(runner_status) and all(runner_status.values()), runner_status)
    profile_hashes = {
        "extended_metrics.py": metadata.get("scoring_profiles", {}).get("ragas", {}).get("code_sha256"),
        "text_metrics.py": metadata.get("scoring_profiles", {}).get("text", {}).get("code_sha256"),
    }
    metric_code_status = {name: bool(expected) and sha256(BASE / name) == expected
                          for name, expected in profile_hashes.items()}
    record("metric_code_hashes", all(metric_code_status.values()), metric_code_status)

    lock_hash = sha256(BASE / "requirements-lock.txt")
    record("dependency_lock_hash", lock_hash == metadata.get("dependency_lock_sha256"),
           {"expected": metadata.get("dependency_lock_sha256"), "actual": lock_hash})

    text_rows = []
    rouge_mismatches = []
    for row in rows:
        text = row.get("metrics", {}).get("text", {})
        if text.get("status") != "ok":
            continue
        if not row.get("response") or not row.get("reference"):
            rouge_mismatches.append(row["id"])
            continue
        recalculated = score_rouge(row["reference"], row["response"])
        for name in ROUGE_TYPES:
            for field in ("precision", "recall", "f1"):
                saved = text.get("rouge", {}).get(name, {}).get(field)
                if not same_number(saved, recalculated[name][field]):
                    rouge_mismatches.append(f"{row['id']}:{name}:{field}")
        text_rows.append(row)
    record("rouge_recalculation", not rouge_mismatches,
           {"cases_recalculated": len(text_rows), "mismatches": rouge_mismatches})

    groups = {
        "all": rows,
        "technical": [row for row in rows if row["category"] == "technical"],
        "faq": [row for row in rows if row["category"] == "faq"],
        "out_of_corpus": [row for row in rows if row["category"] == "out_of_corpus"],
    }
    recalculated_summary = {name: summarize_group(group, include_text=True) for name, group in groups.items()}
    record("summary_recalculation", not same_tree(payload.get("summary"), recalculated_summary),
           {"mismatches": same_tree(payload.get("summary"), recalculated_summary)})
    record("summary_file_matches_results", not same_tree(stored_summary, payload.get("summary")),
           {"mismatches": same_tree(stored_summary, payload.get("summary"))})

    with (directory / "results.csv").open(encoding="utf-8-sig", newline="") as handle:
        csv_rows = list(csv.DictReader(handle))
    csv_by_id = {row.get("id"): row for row in csv_rows}
    csv_mismatches = []
    if len(csv_rows) != len(rows) or len(csv_by_id) != len(csv_rows) or set(csv_by_id) != set(actual_ids):
        csv_mismatches.append("case_ids")
    for row in rows:
        saved = csv_by_id.get(row["id"])
        if not saved:
            continue
        expected_fields = {
            "category": row["category"],
            "retrieval_status": row["retrieval_status"],
            "generation_status": row["generation_status"],
            "context_count": len(row["retrieved_contexts"]),
        }
        for field, expected in expected_fields.items():
            if str(saved.get(field, "")) != str(expected):
                csv_mismatches.append(f"{row['id']}:{field}")
        for name in RAGAS_METRICS:
            value = metric_value(row, name)
            csv_value = saved.get(name, "")
            if value is None and csv_value:
                csv_mismatches.append(f"{row['id']}:{name}")
            elif value is not None and (not csv_value or not same_number(csv_value, value)):
                csv_mismatches.append(f"{row['id']}:{name}")
        for name in ROUGE_TYPES:
            value = metric_value(row, name)
            csv_value = saved.get(name + "_f1", "")
            if value is None and csv_value:
                csv_mismatches.append(f"{row['id']}:{name}_f1")
            elif value is not None and (not csv_value or not same_number(csv_value, value)):
                csv_mismatches.append(f"{row['id']}:{name}_f1")
    record("csv_matches_case_results", not csv_mismatches, {"mismatches": csv_mismatches})

    report_mismatches = []
    for group_name, group_summary in recalculated_summary.items():
        if f"## {group_name}" not in report:
            report_mismatches.append(f"group:{group_name}")
        for name, result in group_summary["metrics"].items():
            if result["mean"] is not None and f"| {name} | {result['mean']:.4f} | {result['evaluated']} |" not in report:
                report_mismatches.append(f"metric:{group_name}:{name}")
    record("markdown_report_matches_summary", not report_mismatches, {"mismatches": report_mismatches})

    return {
        "verification": "PASS" if all(check["status"] == "PASS" for check in checks) else "FAIL",
        "scope": "offline replay of frozen outputs; Ragas judge scores are verified from stored per-case values, not re-inferred",
        "run": str(directory.relative_to(BASE.parent).as_posix()),
        "source_commit": metadata.get("git_commit"),
        "generator": config.get("model"),
        "judge": metadata.get("judge_model"),
        "case_count": len(rows),
        "checks": checks,
        "artifact_sha256": {
            name: sha256(directory / name)
            for name in ("results.json", "results.csv", "summary.json", "report.md")
        },
    }


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run", type=Path, required=True, help="Corrida congelada dentro de .local/ragas")
    parser.add_argument("--source-snapshot", action="append", default=[],
                        help="Archivo fuente congelado como ruta/codigo=archivo/snapshot")
    parser.add_argument("--output", type=Path, help="Guarda el manifiesto fuera de la corrida original")
    args = parser.parse_args(argv)
    try:
        result = verify(args.run, load_source_snapshots(args.source_snapshot))
    except Exception as error:
        print(json.dumps({"verification": "FAIL", "error_type": type(error).__name__}, indent=2), file=sys.stderr)
        return 1
    serialized = json.dumps(result, ensure_ascii=False, indent=2, sort_keys=True)
    print(serialized)
    if args.output:
        output = args.output.resolve()
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(serialized + "\n", encoding="utf-8")
    return 0 if result["verification"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
