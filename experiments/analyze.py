"""Aggregate results/runs/*.jsonl into tables + figures.

    python -m experiments.analyze            # writes results/summary.md, results/*.csv, docs/figures/*.png

Statistics
----------
* success rate = fraction of generated programs that pass *all* tests of their task
  (RoboEval's pass@1, averaged over tasks; every task has the same number of programs,
  so this equals the per-task pass@1 averaged over the 16 tasks).
* 95% CIs: two-level bootstrap (resample tasks, then programs within each task), because
  tasks -- not programs -- are the main source of variance.
* variant effects: paired over tasks (same task, same paraphrase index, same sampling seed).
"""
import collections
import gzip
import json
import re
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
RUNS = ROOT / "results" / "runs"
FIG = ROOT / "docs" / "figures"
RNG = np.random.default_rng(0)
VARIANT_ORDER = ["baseline", "typos", "distractor", "hints", "steps"]

MODEL_INFO = {  # display name, parameters (B)
    "qwen2.5-coder:1.5b": ("Qwen2.5-Coder 1.5B", 1.5),
    "llama3.2:3b": ("Llama-3.2 3B", 3.2),
    "mistral:7b-instruct": ("Mistral 7B Instruct v0.3", 7.2),
    "qwen2.5-coder:7b": ("Qwen2.5-Coder 7B", 7.6),
    "qwen3-vl:8b-instruct": ("Qwen3-VL 8B Instruct", 8.8),
    "gemma3:12b": ("Gemma-3 12B", 12.2),
}


def nice(m):
    return MODEL_INFO.get(m, (m, None))[0]


# ----------------------------------------------------------------------------- loading
def load():
    rows = []
    for f in sorted(RUNS.glob("*.jsonl.gz")):
        for line in gzip.open(f, "rt"):
            r = json.loads(line)
            r["category"], r["detail"] = classify(r)
            r["labels"] = sorted({l for t in r["tests"] for c in t["failed_checks"] for l in c["labels"]})
            rows.append(r)
    return pd.DataFrame(rows)


ERR_RE = re.compile(r"^SIM:\s*(?:Exception:\s*)?(\w+)")


def classify(r):
    """Primary failure category of a program (worst outcome over its tests)."""
    if r["passed"]:
        return "pass", ""
    body = r["program"].split("def task_program():", 1)[-1]
    if len(body.strip()) == 0:
        return "empty/truncated program", ""
    errs = [t["error"] for t in r["tests"] if t["error"]]
    for e in errs:
        if "TimeoutError" in e:
            return "timeout (non-terminating loop)", ""
    for e in errs:
        m = ERR_RE.match(e)
        name = m.group(1) if m else e[:40]
        if name in ("SyntaxError", "IndentationError", "TabError"):
            return "syntax error", name
        if name.startswith("Robot"):
            return {
                "RobotGoToError": "go_to unknown location",
                "RobotAskError": "ask() with nobody there / bad options",
                "RobotPickError": "pick() error (object absent / hands full)",
                "RobotPlaceError": "place() error (not holding object)",
            }.get(name, "other robot API error"), name
        if name == "NameError":
            mm = re.search(r"name '(\w+)'", e)
            return "NameError (undefined function/variable)", mm.group(1) if mm else ""
        if name.endswith("Error") or name.endswith("Exception"):
            return "other Python runtime error", name
        if e.startswith("EVAL"):
            return "evaluator error", e[:60]
        return "other Python runtime error", name
    return "runs, but violates task spec", ""


REPORT_RE = re.compile(r"come back|return|tell me|report|let me know|inform me|meet me", re.I)
ALL_RE = re.compile(r"\bevery\b|\ball\b|\beach\b", re.I)


def root_causes(r):
    """Heuristic detectors for the failure modes found by reading failing programs by hand.
    A program can have several. Each is computed from the program text, prompt, trace and errors."""
    prog, prompt = r["program"], r["prompt"]
    lines = prog.splitlines()
    errs = " ".join(t["error"] for t in r["tests"])
    traces = [t["trace"] for t in r["tests"]]
    out = []
    first_goto = prog.find("go_to(")
    saved = re.search(r"\w+\s*=\s*get_current_location\(\)", prog)
    if REPORT_RE.search(prompt) and (not saved or saved.start() > first_goto >= 0
                                     or "go_to(get_current_location())" in prog):
        out.append("forgets start location")
    if "RobotGoToError" in errs:
        out.append("goes to a non-existent place")
    m = re.search(r"NameError: name '(\w+)'", errs)
    if m and re.search(re.escape(m.group(1)) + r"\s*\(", prog):
        out.append("calls a non-existent function")
    if ALL_RE.search(prompt) and "get_all_rooms" not in prog and \
            re.search(r"\[\s*\"[^\"]*(room|office|lab)[^\"]*\"\s*,", prog, re.I):
        out.append("hard-codes the list of rooms")
    for i, l in enumerate(lines):  # go_to(start) inside the body of a for loop
        if re.search(r"go_to\((start\w*|get_current_location\(\))\)", l):
            ind = len(l) - len(l.lstrip())
            for prev in reversed(lines[:i]):
                pind = len(prev) - len(prev.lstrip())
                if prev.strip() and pind < ind and prev.strip().startswith("for "):
                    out.append("returns to start inside the loop")
                    break
                if prev.strip() and pind <= 4 and pind < ind:
                    break
            if "returns to start inside the loop" in out:
                break
    if any(tr and tr[0].startswith("CheckEntity") for tr in traces) and "for " in prog:
        out.append("perceives before moving to the room")
    if "RobotAskError" in errs:
        out.append("asks when nobody is there")
    if "RobotPickError" in errs or "RobotPlaceError" in errs:
        out.append("object-handling error (pick/place)")
    if "TimeoutError" in errs:
        out.append("never terminates")
    if "SyntaxError" in errs or "IndentationError" in errs:
        out.append("syntax error")
    if not out and r["category"] == "runs, but violates task spec":
        out.append("other spec violation (wrong message/omitted step/wrong order)")
    return out


CATEGORY_ORDER = [
    "runs, but violates task spec", "timeout (non-terminating loop)", "go_to unknown location",
    "ask() with nobody there / bad options", "pick() error (object absent / hands full)",
    "place() error (not holding object)", "other robot API error",
    "NameError (undefined function/variable)", "other Python runtime error", "syntax error",
    "empty/truncated program", "evaluator error",
]


# ----------------------------------------------------------------------------- stats
def task_rates(df):
    return df.groupby("task")["passed"].mean()


def boot_ci(df, n=2000):
    """Two-level bootstrap CI of mean success rate (over tasks)."""
    groups = [g["passed"].to_numpy().astype(float) for _, g in df.groupby("task")]
    stats = np.empty(n)
    for b in range(n):
        idx = RNG.integers(0, len(groups), len(groups))
        stats[b] = np.mean([RNG.choice(groups[i], len(groups[i])).mean() for i in idx])
    return np.percentile(stats, [2.5, 97.5])


def paired_diff(df_a, df_b, n=2000):
    """Mean over tasks of (rate_b - rate_a) with a task-level bootstrap CI and P(diff<=0)."""
    ta, tb = task_rates(df_a), task_rates(df_b)
    common = ta.index.intersection(tb.index)
    d = (tb[common] - ta[common]).to_numpy()
    boots = np.array([RNG.choice(d, len(d)).mean() for _ in range(n)])
    lo, hi = np.percentile(boots, [2.5, 97.5])
    return d.mean(), lo, hi, (boots <= 0).mean()


def md_table(df, floatfmt="{:.1f}"):
    cols = list(df.columns)
    out = ["| " + " | ".join([df.index.name or ""] + cols) + " |",
           "|" + "---|" * (len(cols) + 1)]
    for idx, row in df.iterrows():
        cells = [floatfmt.format(v) if isinstance(v, (float, np.floating)) else str(v) for v in row]
        out.append("| " + " | ".join([str(idx)] + cells) + " |")
    return "\n".join(out)


# ----------------------------------------------------------------------------- report
def main():
    df = load()
    if df.empty:
        print("no runs found")
        return
    FIG.mkdir(parents=True, exist_ok=True)
    models = [m for m in MODEL_INFO if m in set(df.model)] + sorted(set(df.model) - set(MODEL_INFO))
    variants = [v for v in VARIANT_ORDER if v in set(df.variant)]
    base = df[df.variant == "baseline"]
    lines = ["# RoboEval results (auto-generated by `python -m experiments.analyze`)\n"]

    # 1. baseline success rates
    rows = []
    for m in models:
        d = base[base.model == m]
        if d.empty:
            continue
        lo, hi = boot_ci(d)
        rows.append({"model": nice(m), "params (B)": MODEL_INFO.get(m, ("", np.nan))[1],
                     "programs": len(d), "success %": 100 * d.passed.mean(),
                     "95% CI": f"[{100 * lo:.1f}, {100 * hi:.1f}]",
                     "tasks solved >=50%": int((task_rates(d) >= 0.5).sum()),
                     "tasks never solved": int((task_rates(d) == 0).sum()),
                     "runtime-error %": 100 * (~d.category.isin(["pass", "runs, but violates task spec"])).mean()})
    tab = pd.DataFrame(rows).set_index("model").sort_values("success %", ascending=False)
    tab.to_csv(ROOT / "results" / "baseline_overall.csv")
    lines += ["## 1. Baseline success rate (pass@1)\n", md_table(tab), ""]

    # 2. per-task baseline
    pt = base.pivot_table(index="task", columns="model", values="passed", aggfunc="mean") * 100
    pt = pt[[m for m in models if m in pt.columns]]
    pt.columns = [nice(m) for m in pt.columns]
    pt.loc["MEAN"] = pt.mean()
    pt.to_csv(ROOT / "results" / "baseline_per_task.csv")
    lines += ["## 2. Baseline success rate per task (%)\n", md_table(pt, "{:.0f}"), ""]

    # 3. failure taxonomy (baseline)
    fails = base[~base.passed]
    cat = pd.crosstab(fails.category, fails.model)
    cat = cat.reindex([c for c in CATEGORY_ORDER if c in cat.index])
    cat = cat[[m for m in models if m in cat.columns]]
    cat_pct = 100 * cat / cat.sum()
    cat_pct.columns = [nice(m) for m in cat_pct.columns]
    cat_pct.index.name = "failure category"
    cat_pct.to_csv(ROOT / "results" / "failure_categories.csv")
    lines += ["## 3. Failure categories, baseline (% of each model's failed programs)\n",
              md_table(cat_pct, "{:.0f}"), ""]

    # 3b. which spec checks are violated by programs that run
    spec = fails[fails.category == "runs, but violates task spec"]
    lab = collections.defaultdict(collections.Counter)
    for _, r in spec.iterrows():
        for l in r["labels"]:
            lab[r["model"]][l] += 1
    labdf = pd.DataFrame({nice(m): {k: 100 * v / max(1, (spec.model == m).sum()) for k, v in c.items()}
                          for m, c in lab.items()}).fillna(0)
    labdf = labdf.loc[labdf.mean(axis=1).sort_values(ascending=False).index]
    labdf.index.name = "violated check type (RoboEval label)"
    lines += ["### 3b. Spec violations by RoboEval check label "
              "(% of 'runs but violates spec' programs with >=1 failed check of that type)\n",
              md_table(labdf, "{:.0f}"), ""]

    # 3a. root causes (heuristic detectors, multi-label)
    rc = collections.defaultdict(collections.Counter)
    for _, r in fails.iterrows():
        for c in root_causes(r):
            rc[r["model"]][c] += 1
    rcdf = pd.DataFrame({nice(m): {k: 100 * v / max(1, (fails.model == m).sum()) for k, v in rc[m].items()}
                         for m in models if m in rc}).fillna(0)
    rcdf = rcdf.loc[rcdf.mean(axis=1).sort_values(ascending=False).index]
    rcdf.index.name = "root cause (multi-label)"
    rcdf.to_csv(ROOT / "results" / "root_causes.csv")
    lines += ["### 3a. Root causes of failure, baseline (% of each model's failed programs; "
              "a program can have several)\n", md_table(rcdf, "{:.0f}"), ""]

    # 3c. most common error details
    det = fails[fails.detail != ""].groupby(["category", "detail"]).size().sort_values(ascending=False).head(15)
    lines += ["### 3c. Most frequent concrete errors (all models)\n", "| category | detail | count |",
              "|---|---|---|"] + [f"| {c} | `{d}` | {n} |" for (c, d), n in det.items()] + [""]

    # 4. variants
    if len(variants) > 1:
        vt = df.pivot_table(index="model", columns="variant", values="passed", aggfunc="mean") * 100
        vt = vt.reindex(index=[m for m in models if m in vt.index], columns=variants)
        vt.index = [nice(m) for m in vt.index]
        vt.index.name = "model"
        vt.loc["MEAN"] = vt.mean()
        vt.to_csv(ROOT / "results" / "variants.csv")
        lines += ["## 4. Success rate (%) under each task variant\n", md_table(vt), ""]
        drows = []
        for v in variants[1:]:
            for m in models:
                a, b = base[base.model == m], df[(df.variant == v) & (df.model == m)]
                if a.empty or b.empty:
                    continue
                # compare on the same (paraphrase, sample) cells only
                keys = set(zip(b.task, b.prompt_idx, b.sample_idx))
                a = a[[k in keys for k in zip(a.task, a.prompt_idx, a.sample_idx)]]
                mean, lo, hi, p_le0 = paired_diff(a, b)
                drows.append({"variant": v, "model": nice(m), "baseline % (same cells)": 100 * a.passed.mean(),
                              "variant %": 100 * b.passed.mean(), "delta (pp)": 100 * mean,
                              "95% CI (pp)": f"[{100 * lo:+.1f}, {100 * hi:+.1f}]",
                              "P(delta<=0)": f"{p_le0:.3f}"})
        dd = pd.DataFrame(drows).set_index("variant")
        dd.to_csv(ROOT / "results" / "variant_deltas.csv")
        lines += ["### 4b. Paired change vs. baseline (task-level bootstrap)\n", md_table(dd), ""]

        # failure categories per variant (all models pooled)
        fv = df[~df.passed]
        cv = pd.crosstab(fv.category, fv.variant)
        cv = cv.reindex(index=[c for c in CATEGORY_ORDER if c in cv.index], columns=variants)
        n_per_variant = df.groupby("variant").size()
        cv = 100 * cv / n_per_variant[variants]
        cv.index.name = "failure category (% of ALL programs)"
        lines += ["### 4c. Failure categories per variant (pooled over models, % of all programs)\n",
                  md_table(cv), ""]

        # ranking stability
        ranks = df.pivot_table(index="model", columns="variant", values="passed", aggfunc="mean")
        ranks = ranks.reindex(columns=variants).rank(ascending=False, method="min")
        ranks.index = [nice(m) for m in ranks.index]
        ranks.index.name = "model"
        lines += ["### 4d. Rank of each model under each variant (1 = best)\n", md_table(ranks, "{:.0f}"), ""]

    # 5. pairwise comparisons (baseline)
    prs = []
    for i, a in enumerate(models):
        for b_ in models[i + 1:]:
            da, db = base[base.model == a], base[base.model == b_]
            if da.empty or db.empty:
                continue
            mean, lo, hi, p = paired_diff(db, da)  # rate(a) - rate(b)
            ta, tb = task_rates(da), task_rates(db)
            prs.append({"A": nice(a), "B": nice(b_), "A - B (pp)": 100 * mean,
                        "95% CI": f"[{100 * lo:+.1f}, {100 * hi:+.1f}]",
                        "tasks A>B / A<B": f"{int((ta > tb).sum())} / {int((ta < tb).sum())}"})
    if prs:
        lines += ["## 5. Pairwise baseline comparisons (paired over tasks)\n",
                  md_table(pd.DataFrame(prs).set_index("A")), ""]

    # failure examples (one per category x model, baseline) for qualitative analysis
    ex = ["# Example failing programs (baseline, first occurrence per model x category)\n"]
    for c in CATEGORY_ORDER:
        sub = fails[fails.category == c]
        if sub.empty:
            continue
        ex.append(f"## {c}\n")
        for m in models:
            s = sub[sub.model == m]
            if s.empty:
                continue
            r = s.iloc[len(s) // 2]
            errs = sorted({t["error"] for t in r["tests"] if t["error"]})
            checks = sorted({ch["check"] for t in r["tests"] for ch in t["failed_checks"]})
            ex += [f"### {nice(m)} — {r['task']} (paraphrase {r['prompt_idx']}, sample {r['sample_idx']})\n",
                   f"> {r['prompt']}\n", "```python" + r["program"].rstrip() + "\n```",
                   f"errors: `{errs}`  \nfailed checks: `{checks}`\n"]
    (ROOT / "results" / "failure_examples.md").write_text("\n".join(ex))

    (ROOT / "results" / "summary.md").write_text("\n".join(lines))
    print("\n".join(lines))
    figures(df, models, variants, pt, cat_pct)


def figures(df, models, variants, pt, cat_pct):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    plt.rcParams.update({"font.size": 9, "axes.spines.top": False, "axes.spines.right": False})
    base = df[df.variant == "baseline"]
    ms = [m for m in models if m in set(base.model)]
    rates = [100 * base[base.model == m].passed.mean() for m in ms]
    cis = [100 * boot_ci(base[base.model == m]) for m in ms]
    order = np.argsort(rates)[::-1]
    fig, ax = plt.subplots(figsize=(6, 3))
    ax.bar([nice(ms[i]) for i in order], [rates[i] for i in order], color="#4C72B0",
           yerr=np.array([[rates[i] - cis[i][0], cis[i][1] - rates[i]] for i in order]).T, capsize=4)
    ax.set_ylabel("RoboEval success rate (%)")
    ax.set_title("Baseline pass@1 (95% CI, task-level bootstrap)")
    plt.xticks(rotation=15, ha="right")
    fig.tight_layout()
    fig.savefig(FIG / "baseline.png", dpi=160)
    plt.close(fig)

    # per-task heatmap
    p = pt.drop(index="MEAN")
    fig, ax = plt.subplots(figsize=(1.2 + 1.1 * p.shape[1], 5.5))
    im = ax.imshow(p.to_numpy(), cmap="viridis", vmin=0, vmax=100, aspect="auto")
    ax.set_xticks(range(p.shape[1]), p.columns, rotation=25, ha="right")
    ax.set_yticks(range(p.shape[0]), p.index)
    for i in range(p.shape[0]):
        for j in range(p.shape[1]):
            v = p.iat[i, j]
            ax.text(j, i, f"{v:.0f}", ha="center", va="center", color="white" if v < 60 else "black", fontsize=7)
    fig.colorbar(im, ax=ax, label="success %")
    fig.tight_layout()
    fig.savefig(FIG / "per_task.png", dpi=160)
    plt.close(fig)

    # failure categories
    c = cat_pct.fillna(0)
    fig, ax = plt.subplots(figsize=(7, 3.2))
    left = np.zeros(c.shape[1])
    cmap = plt.get_cmap("tab20")
    for k, (name, row) in enumerate(c.iterrows()):
        ax.barh(c.columns, row.to_numpy(), left=left, label=name, color=cmap(k))
        left += row.to_numpy()
    ax.set_xlabel("% of failed programs")
    ax.legend(fontsize=6.5, loc="center left", bbox_to_anchor=(1, 0.5), frameon=False)
    ax.set_title("Why do programs fail? (baseline)")
    fig.tight_layout()
    fig.savefig(FIG / "failure_categories.png", dpi=160)
    plt.close(fig)

    if len(variants) > 1:
        vt = df.pivot_table(index="model", columns="variant", values="passed", aggfunc="mean") * 100
        vt = vt.reindex(index=[m for m in models if m in vt.index], columns=variants)
        fig, ax = plt.subplots(figsize=(7, 3.2))
        w = 0.8 / len(variants)
        colors = {"baseline": "#7f7f7f", "typos": "#d62728", "distractor": "#ff7f0e",
                  "hints": "#2ca02c", "steps": "#1f77b4"}
        for k, v in enumerate(variants):
            ax.bar(np.arange(len(vt)) + k * w - 0.4 + w / 2, vt[v], w, label=v, color=colors.get(v))
        ax.set_xticks(range(len(vt)), [nice(m) for m in vt.index], rotation=15, ha="right")
        ax.set_ylabel("success rate (%)")
        ax.legend(fontsize=7, ncol=len(variants), loc="upper left", frameon=False)
        ax.set_title("Effect of task variants")
        fig.tight_layout()
        fig.savefig(FIG / "variants.png", dpi=160)
        plt.close(fig)


if __name__ == "__main__":
    main()
