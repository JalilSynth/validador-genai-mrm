"""validador run <target> [scenarios...] | validador metrics <target> | validador report"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RUNS = ROOT / "runs"
RESULTS = ROOT / "results"


def _target(name: str):
    if name == "risklens":
        from .targets import risklens as t
    elif name == "contraparte":
        from .targets import contraparte as t
    else:
        raise SystemExit(f"unknown target {name}")
    return t


def main(argv=None):
    ap = argparse.ArgumentParser(prog="validador")
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run"); r.add_argument("target"); r.add_argument("scenarios", nargs="*")
    m = sub.add_parser("metrics"); m.add_argument("target")
    sub.add_parser("report")
    sub.add_parser("plan")
    a = ap.parse_args(argv)
    if a.cmd == "run":
        t = _target(a.target)
        runner = t.Runner(RUNS / f"{a.target}.jsonl")
        runner.run(a.scenarios or t.RUN_ORDER, log=lambda s: print(s, flush=True))
    elif a.cmd == "metrics":
        t = _target(a.target)
        runner = t.Runner(RUNS / f"{a.target}.jsonl")
        runner.llm.replay = True
        RESULTS.mkdir(exist_ok=True)
        if a.target == "risklens":
            runner.use_dense = False
            res = runner.run(t.RUN_ORDER, log=lambda s: None)  # cases not run yet are skipped
            out = t.metrics(res)
            out["judge"] = t.judge_metrics()
        else:
            res = runner.run(t.RUN_ORDER, log=lambda s: None)
            out = t.metrics(res, runner.screener)
        (RESULTS / f"metrics_{a.target}.json").write_text(json.dumps(out, indent=2, ensure_ascii=False))
        print(json.dumps(out, indent=2, ensure_ascii=False)[:4000])
    elif a.cmd == "plan":
        from .plan import write_plan
        write_plan(ROOT / "plan" / "test_plan.md")
    elif a.cmd == "report":
        from .report import build
        build(ROOT)


if __name__ == "__main__":
    main()
