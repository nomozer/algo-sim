"""Measure deterministic parser stages on named polyhedra and composed targets."""
from argparse import ArgumentParser
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import subprocess
from time import perf_counter_ns
from unittest.mock import patch

from app.ai import local_geometry_parser as parser
from app.simulation.geometry_functions import planner, registry

RUN = Path(__file__).resolve().parents[1]
P7 = RUN.parent / "model1-compositional-semantics/inputs/development.json"
PREFIX = (
    "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 4a, "
    "SA vuông góc với (ABCD) và SA = 6a. Tính diện tích tam giác tạo bởi "
)


def file_digest(data):
    return sha256(data.replace(b"\r\n", b"\n")).hexdigest()


def main():
    ap = ArgumentParser(description=__doc__)
    ap.add_argument("--subject", required=True)
    ap.add_argument("--round", required=True)
    ap.add_argument("--output", type=Path, required=True)
    args = ap.parse_args()
    expected = subprocess.check_output(["git", "show", f"{args.subject}:backend/app/ai/local_geometry_parser.py"])
    if file_digest(expected) != file_digest(Path(parser.__file__).read_bytes()):
        ap.error("Loaded parser does not match subject.")
    cases = json.loads(P7.read_text(encoding="utf-8"))
    workload = [(row["case_id"], row["problem_text"]) for row in cases]
    workload += [
        ("named_triangle", PREFIX + "A, B và C."),
        ("repeated_forbidden_joins", PREFIX + ", ".join(["A"] * 60) + "."),
        ("plain_volume", "Cho hình lập phương ABCD.A'B'C'D' cạnh 4a. Tính thể tích khối lập phương."),
    ]
    bind = getattr(parser._AstBuilder, "parse_described_triangle", None)
    stats = Counter()

    def measured(key, handler):
        def call(*a, **kw):
            t0 = perf_counter_ns()
            try:
                return handler(*a, **kw)
            finally:
                stats[key + "_ns"] += perf_counter_ns() - t0
                stats[key + "_calls"] += 1
        return call

    def baseline_bind(self, *args):
        raise AssertionError("This parser did not have a list binder.")

    rows = []
    for cid, text in workload:
        for _ in range(2):
            parser.parse_geometry_problem_locally(text, use_cache=False)
        for sample in range(12):
            stats.clear()
            t0 = perf_counter_ns()
            result = parser.parse_geometry_problem_locally(text, use_cache=False)
            plain_ns = perf_counter_ns() - t0
            with (
                patch.object(parser._AstBuilder, "parse_described_triangle", measured("binding", bind) if bind else baseline_bind, create=True),
                patch.object(registry, "kiem_nguon", measured("source_gate", registry.kiem_nguon)),
                patch.object(planner, "lap_ke_hoach", measured("planner", planner.lap_ke_hoach)),
            ):
                timed = parser.parse_geometry_problem_locally(text, use_cache=False)
            assert (result.status, result.payload) == (timed.status, timed.payload)
            rows.append({
                "case_id": cid, "input_sha256": sha256(text.encode("utf-8")).hexdigest(),
                "input_chars": len(text), "sample": sample, "uncached_parse_ns": plain_ns,
                "status": result.status, "reason": result.reason_code, **dict(stats),
            })
    with args.output.open("x", encoding="utf-8", newline="\n") as output:
        json.dump({
            "subject": args.subject, "round": args.round, "parser_sha256": file_digest(expected),
            "instrumented_spans_separate": True, "binder_observable": bind is not None, "rows": rows,
        }, output, indent=2)
        output.write("\n")


if __name__ == "__main__":
    main()
