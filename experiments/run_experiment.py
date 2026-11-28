"""Generate + evaluate RoboEval programs for one (model, variant) pair.

Example:
    python -m experiments.run_experiment --model qwen3-vl:8b-instruct --variant baseline -n 5

Outputs (all under results/):
    results/completions/<variant>/<model_slug>/<Task>_<prompt>_<sample>.py   raw completions (RoboEval format)
    results/runs/<variant>__<model_slug>.jsonl                              one row per program
Evaluation semantics are identical to benchmark/simple_tracer.evaluate_trace (same simulator,
same temporal checks, same 1 s simulation timeout); we additionally record which individual
checks failed (by re-running each test with VERBOSE=True) to build a failure taxonomy.
"""
import argparse
import contextlib
import gzip
import io
import json
import re
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from benchmark.simple_tracer import run_simulation  # noqa: E402
from code_generation.completions import completions  # noqa: E402
from misc.utils import load_module, read_benchmark  # noqa: E402
from models.OllamaModel import OllamaModel  # noqa: E402
from experiments.variants import VARIANTS  # noqa: E402

STOP = ["\n#", "\ndef", "\nclass", "```"]  # same as roboeval.py for completion models
# Extra stop marker applied to ALL models at evaluation time: in raw mode Qwen2.5-Coder-1.5B sometimes
# prints its fill-in-the-middle special token (<|fim_middle|>) as text instead of stopping.
SPECIAL_TOKEN_STOP = "<|"
CHECK_RE = re.compile(r"^(.*?): (True|False)\. Labels: \[(.*)\]$")


def slug(model: str) -> str:
    return model.replace(":", "_").replace("/", "_")


def failed_checks(test_fn, trace_elements):
    """Re-run a test with VERBOSE=True and parse the sub-checks that evaluated to False."""
    buf = io.StringIO()
    try:
        with contextlib.redirect_stdout(buf):
            test_fn(trace_elements, VERBOSE=True)
    except Exception:
        pass
    out = []
    for line in buf.getvalue().splitlines():
        m = CHECK_RE.match(line.strip())
        if m and m.group(2) == "False":
            labels = [l.strip().strip("'\"") for l in m.group(3).split(",") if l.strip()]
            out.append({"check": m.group(1), "labels": labels})
    return out


def read_completions_robust(path: Path) -> pd.DataFrame:
    # Like misc.utils.read_completions, but tolerates files written by the original harness whose
    # triple-quoted `completion` literal is broken by a completion that itself contains triple quotes.
    rows = []
    for i, f in enumerate(sorted(path.glob("*.py"))):
        try:
            mod = load_module(f"c{i}", str(f))
            name, prompt, completion = mod.name, mod.prompt, mod.completion
        except SyntaxError:
            text = f.read_text()
            name = json.loads(re.search(r"^name = (.*)$", text, re.M).group(1))
            prompt = json.loads(re.search(r"^prompt = (.*)$", text, re.M).group(1))
            start = text.index('completion = """') + len('completion = """')
            completion = text[start:text.rstrip().rindex('"""')]
        completion = completion.split(SPECIAL_TOKEN_STOP)[0]
        rows.append({"name": name, "detailed_name": f.stem, "prompt": prompt, "completion": completion})
    return pd.DataFrame(rows)


def evaluate_program(row, tests, timeout):
    """Mirror of evaluate_trace for a single program; returns a dict."""
    results = []
    for idx, test in enumerate(tests):
        rec = {"test": idx, "is_sat": False, "error": "", "status": None, "failed_checks": [], "trace": []}
        try:
            trace, status = run_simulation(row["name"], row["completion"], idx, timeout)
            rec["status"] = status
            if not test["timeout"] and status == "timeout":
                raise Exception("TimeoutError: program should not timeout")
            rec["trace"] = [t.convert_to_str() for t in trace][:60]
        except Exception as e:
            rec["error"] = f"SIM: {e}"
            results.append(rec)
            continue
        try:
            sat = test["test"](trace)
            assert isinstance(sat, bool)
            rec["is_sat"] = sat
            if not sat:
                rec["failed_checks"] = failed_checks(test["test"], trace)
        except Exception as e:
            rec["error"] = f"EVAL: {e}"
        results.append(rec)
    return results


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", required=True, help="Ollama model tag, e.g. mistral:7b-instruct")
    ap.add_argument("--variant", default="baseline", choices=sorted(VARIANTS))
    ap.add_argument("-n", "--num-completions", type=int, default=5)
    ap.add_argument("--temperature", type=float, default=0.2)
    ap.add_argument("--top-p", type=float, default=0.95)
    ap.add_argument("--max-tokens", type=int, default=512)
    ap.add_argument("--workers", type=int, default=4, help="concurrent Ollama requests")
    ap.add_argument("--eval-workers", type=int, default=4)
    ap.add_argument("--sim-timeout", type=int, default=1)
    ap.add_argument("--seed", type=int, default=1234)
    ap.add_argument("--tasks", default="*", help="glob over benchmark/tasks/*.py")
    ap.add_argument("--skip-generate", action="store_true")
    args = ap.parse_args()

    variant = VARIANTS[args.variant]
    out_dir = ROOT / "results" / "completions" / args.variant / slug(args.model)
    run_file = ROOT / "results" / "runs" / f"{args.variant}__{slug(args.model)}.jsonl.gz"
    run_file.parent.mkdir(parents=True, exist_ok=True)

    benchmarks = read_benchmark(ROOT / "benchmark" / "tasks", args.tasks)
    problems = benchmarks.copy()
    problems["prompts"] = [
        [variant["transform"](p, name, i) for i, p in enumerate(ps)]
        for name, ps in zip(problems["name"], problems["prompts"])
    ]
    prefix = (ROOT / variant.get("prefix", "code_generation/prompt_prefix.py")).read_text()
    suffix = (ROOT / "code_generation" / "prompt_suffix.py").read_text()

    t0 = time.time()
    if not args.skip_generate:
        model = OllamaModel(args.model, max_workers=args.workers, seed=args.seed)
        completions(model, STOP + [SPECIAL_TOKEN_STOP], args.temperature, args.top_p, args.max_tokens, prefix, suffix,
                    problems, out_dir, args.num_completions)
    gen_time = time.time() - t0

    if out_dir.exists():
        comps = read_completions_robust(out_dir)
    elif args.skip_generate and run_file.exists():
        # Re-score the programs stored in the committed results file (raw completions are not in git).
        with gzip.open(run_file, "rt") as f:
            old = [json.loads(l) for l in f]
        comps = pd.DataFrame([{"name": r["task"], "prompt": r["prompt"], "completion": r["program"],
                               "detailed_name": f"{r['task']}_{r['prompt_idx']}_{r['sample_idx']}"} for r in old])
    else:
        raise SystemExit(f"no completions found in {out_dir}")
    tests_by_name = dict(zip(benchmarks["name"], benchmarks["tests"]))
    comps = comps[comps["name"].isin(tests_by_name)]

    def job(row):
        res = evaluate_program(row, tests_by_name[row["name"]], args.sim_timeout)
        task, p_idx, s_idx = row["detailed_name"].rsplit("_", 2)
        return {
            "model": args.model, "variant": args.variant, "task": task,
            "prompt_idx": int(p_idx), "sample_idx": int(s_idx),
            "prompt": row["prompt"], "program": row["completion"],
            "passed": all(r["is_sat"] for r in res), "tests": res,
        }

    rows = [r for _, r in comps.iterrows()]
    with ThreadPoolExecutor(max_workers=args.eval_workers) as ex, \
            contextlib.redirect_stdout(io.StringIO()):
        records = list(ex.map(job, rows))

    # Re-check load-induced timeouts serially (the simulator timeout is only 1 s).
    for rec in records:
        if any("TimeoutError" in t["error"] for t in rec["tests"]):
            with contextlib.redirect_stdout(io.StringIO()):
                res = evaluate_program({"name": rec["task"], "completion": rec["program"]},
                                       tests_by_name[rec["task"]], args.sim_timeout)
            rec["tests"], rec["passed"] = res, all(r["is_sat"] for r in res)

    with gzip.open(run_file, "wt") as f:
        for rec in records:
            f.write(json.dumps(rec) + "\n")
    n_pass = sum(r["passed"] for r in records)
    print(f"[{args.variant} | {args.model}] {n_pass}/{len(records)} programs pass "
          f"({100 * n_pass / max(1, len(records)):.1f}%), generation took {gen_time / 60:.1f} min")


if __name__ == "__main__":
    main()
