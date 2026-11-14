"""Build RESULTS_LAB.md and figs/index.html from the suite JSON files. Reads only; never trains.

Usage (from ml/):  python lab/report.py
"""
import html
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from lab.util import FIGS, OUT, load_json, log  # noqa: E402


def tbl(header: list[str], rows: list[list]) -> str:
    out = ["| " + " | ".join(header) + " |", "|" + "|".join("---" for _ in header) + "|"]
    out += ["| " + " | ".join("" if c is None else str(c).replace("|", "/") for c in r) + " |" for r in rows]
    return "\n".join(out) + "\n"


def ci(m: dict) -> str:
    return f"{m['accuracy']:.3f} ({m['accuracy_ci95'][0]:.3f}-{m['accuracy_ci95'][1]:.3f})"


def figs_md(names: list[str], title: str | None = None) -> str:
    return "\n".join(f"![{n}](figs/{n})" for n in names) + "\n"


METRIC_GUIDE = (
    "**How to read the metrics.** Accuracy is the share of correct answers; it hides failures when classes are uneven. "
    "Precision answers: when the model says class X, how often is it right? Recall answers: of all the real X, how many did it catch? "
    "F1 combines the two, and macro-F1 averages F1 over classes so a rare class counts as much as a common one (the headline number here). "
    "For safety, recall on the urgent classes matters most (a missed dangerous pothole costs more than a false alarm). "
    "Ranges in brackets are bootstrap 95% confidence intervals: with small test sets, differences smaller than the interval are not real differences.\n"
)


def prf_table(R: dict, split: str, classes: list[str], top: int = 3, key: str = "accuracy") -> str:
    """Per-class precision / recall / F1 for the `top` best models."""
    rows = []
    best = sorted((k for k in R if split in R[k] and "per_class_recall" in R[k][split]), key=lambda k: -R[k][split][key])[:top]
    for k in best:
        m = R[k][split]
        for c in classes:
            rows.append([k, c, f"{m['per_class_precision'][c]:.3f}", f"{m['per_class_recall'][c]:.3f}", f"{m['per_class_f1'][c]:.3f}"])
    return tbl(["Model", "Class", "Precision", "Recall", "F1"], rows) if rows else ""


def text_section(t: dict) -> tuple[str, list[str]]:
    R = {k: v for k, v in t["results"].items() if isinstance(v, dict) and "iid" in v}
    rows = []
    for k, v in sorted(R.items(), key=lambda kv: -kv[1]["ood"]["accuracy"]):
        seeds = v.get("seeds", {})
        sd = f" (mean {seeds['ood_acc']['mean']:.3f} +- {seeds['ood_acc']['std']:.3f} over {seeds['ood_acc']['n']} seeds)" if seeds else ""
        rows.append([k, v["family"], ci(v["iid"]), ci(v["ood"]) + sd, f"{v['ood'].get('macro_precision', float('nan')):.3f}", f"{v['ood'].get('macro_recall', float('nan')):.3f}", f"{v['ood']['macro_f1']:.3f}",
                     f"{v['ece_ood']:.3f}" if v.get("ece_ood") is not None else "", f"{v['ms_per_text']:.2f}", v.get("train_seconds") or "", v.get("params_m") or ""])
    md = ["## Text: complaint category (SYNTHETIC data)\n",
          f"Device: {t['meta']['device']}. Sizes: {t['meta']['sizes']}. In-style = writing styles seen in training; code-mixed = Hinglish and Kanglish, never seen in training. "
          "All data is LLM-written, so scores are optimistic and say little about real citizens.\n",
          tbl(["Model", "Family", "In-style accuracy (95% CI)", "Code-mixed accuracy (95% CI)", "Macro-precision", "Macro-recall", "Macro-F1", "ECE", "ms/text", "Train s", "Params (M)"], rows),
          "Precision, recall and F1 per class for the 3 best models on the code-mixed test:\n", prf_table(R, "ood", t["meta"]["classes"], key="macro_f1")]
    if t["results"].get("_failed"):
        md.append("Models that failed to run: " + "; ".join(f"{k}: {v}" for k, v in t["results"]["_failed"].items()) + "\n")
    if t["meta"].get("llm_missing"):
        md.append(f"The zero-shot LLM and hybrid rows are missing: {t['meta']['llm_missing']} texts were not in the LLM cache.\n")
    return "\n".join(md), t.get("figures", [])


def image_section(im: dict) -> tuple[str, list[str]]:
    md, allf = ["## Images: potholes and garbage\n",
                f"Device: {im['meta']['device']}, {im['meta']['seeds']} seed(s) (cross-source runs: {im['meta'].get('cross_source_seeds', 1)}), {im['meta']['epochs']} epochs. "
                f"Data: {im['meta'].get('data', '')}. Sources: {im['meta'].get('data_summary', {}).get('by_source', '')}.\n",
                "T1 is run three ways. **pooled**: all sources mixed (in-distribution). **HF_to_Pune** and **Pune_to_HF**: train on one source, test on the other. "
                "The cross-source rows are the honest answer to 'does it recognise a pothole or garbage in photos from somewhere it has never seen'.\n", METRIC_GUIDE], []
    for tname, t in im["tasks"].items():
        R = {k: v for k, v in t["results"].items() if isinstance(v, dict) and "test" in v}
        ordinal = tname.startswith("T2")
        rows = []
        for k, v in sorted(R.items(), key=lambda kv: -kv[1]["test"]["macro_f1"]):
            sd = v.get("seeds", {}).get("test_acc")
            row = [k, v["family"], ci(v["test"]), f"{v['test'].get('macro_precision', float('nan')):.3f}", f"{v['test'].get('macro_recall', float('nan')):.3f}", f"{v['test']['macro_f1']:.3f}"]
            if ordinal:
                o = v.get("ordinal", {})
                row += [o.get("within_one_accuracy", ""), o.get("urgent_recall", ""), o.get("urgent_precision", "")]
            row += [f"{v['ece']:.3f}" if v.get("ece") is not None else "", f"{v['ms_per_image']:.1f}", f"{sd['mean']:.3f} +- {sd['std']:.3f}" if sd else ""]
            rows.append(row)
        head = ["Model", "Family", "Test accuracy (95% CI)", "Macro-precision", "Macro-recall", "Macro-F1"] + (["Within one level", "Urgent recall", "Urgent precision"] if ordinal else []) + ["ECE", "ms/image", "Accuracy over seeds"]
        sizes = {s: len(v) for s, v in {}.items()}
        md += [f"### {tname}\n", tbl(head, rows), "Per-class precision, recall and F1 for the 3 best models (by macro-F1):\n", prf_table(R, "test", t["classes"], key="macro_f1")]
        if ordinal:
            md.append("'Urgent' = medium or severe pothole. Recall of urgent potholes is the safety-relevant number; 'within one level' is the triage-friendly accuracy.\n")
        if t.get("ablations"):
            md += ["Ablations on pothole severity (single run):\n", tbl(["Setting", "Test accuracy"], [[k, v] for k, v in t["ablations"].items()])]
        if t["results"].get("_failed"):
            md.append("Failed: " + "; ".join(f"{k}: {v}" for k, v in t["results"]["_failed"].items()) + "\n")
        allf += t.get("figures", [])
    return "\n".join(md), allf


def tabular_section(tb: dict) -> tuple[str, list[str]]:
    md, allf = [], []
    if "nyc_resolution" in tb:
        n = tb["nyc_resolution"]
        md += ["## NYC 311 resolution time (real data, New York; not used in app scoring)\n", f"Split: {n['split']}; rows {n['sizes']}.\n",
               tbl(["Model", "Family", "MAE (days)", "Median abs error (days)", "R2 (log hours)", "Train s"],
                   [[k, v["family"], v["mae_days"], v["median_abs_error_days"], v["r2_log_hours"], v.get("train_seconds") or ""] for k, v in sorted(n["regression"].items(), key=lambda kv: kv[1]["mae_days"])]),
               "Deadline miss (more than 7 days):\n", tbl(["Model", "ROC-AUC", "PR-AUC", "Brier", "ECE"], [[k, v["roc_auc"], v["pr_auc"], v["brier"], v["ece"]] for k, v in sorted(n["deadline_miss"].items(), key=lambda kv: -kv[1]["roc_auc"])])]
        if n.get("survival_cindex"):
            md += [f"Survival (concordance index; {n['survival_note']}):\n", tbl(["Model", "C-index"], [[k, v] for k, v in sorted(n["survival_cindex"].items(), key=lambda kv: -kv[1])])]
        allf += n["figures"]
    if "bengaluru_forecast" in tb:
        f = tb["bengaluru_forecast"]
        md += ["## Bengaluru weekly complaint forecasting (real BBMP data 2020-2025)\n", f"{f['meta']['series']} ward-category series, {f['meta']['weeks']} weeks. Split: {f['meta']['split']}. {f['meta']['note']}.\n",
               "Caveat: the BBMP records have no complaint text, photos, coordinates or closing dates, so they support only weekly forecasting and rejection prediction (no text/photo classification or resolution-time results from Bengaluru).\n"]
        for h, v in f["horizons"].items():
            md += [f"### Horizon {h[1:]} week(s)\n", tbl(["Model", "Family", "MAE", "RMSE", "Poisson deviance", "Hotspot hit-rate (top 10)", "Train s"],
                                                         [[k, r["family"], r["mae"], r["rmse"], r["poisson_deviance"], r.get("hotspot_hit_rate_top10"), r.get("train_seconds") or ""] for k, r in sorted(v["results"].items(), key=lambda kv: kv[1]["mae"])])]
            allf += v["figures"]
    if "bengaluru_rejection" in tb:
        r = tb["bengaluru_rejection"]
        md += ["## Bengaluru: which complaints are rejected or marked non-relevant (real BBMP data)\n", f"Rows {r['sizes']}; rejection rate in test {r['rejected_rate_test']:.1%}. Split: {r['split']}.\n",
               tbl(["Model", "PR-AUC", "ROC-AUC", "Brier", "ECE", "Train s"], [[k, v["pr_auc"], v["roc_auc"], v["brier"], v["ece"], v.get("train_seconds") or ""] for k, v in sorted(r["results"].items(), key=lambda kv: -kv[1]["pr_auc"])])]
        allf += r["figures"]
    return "\n".join(md), allf


def main() -> None:
    parts, figs = ["# CivicMind AI: model comparison (lab suite)\n",
                   "Every table is produced from the JSON files next to this report. Confidence intervals are bootstrap 95%. 'Baseline' rows are the simple reference each family must beat. "
                   "Read the caveats: text data is synthetic, the photos are not verified as Bengaluru, and the NYC data is not Bengaluru.\n"], []
    for name, fn in (("text_suite.json", text_section), ("image_suite.json", image_section), ("tabular_suite.json", tabular_section)):
        d = load_json(name)
        if d is None:
            parts.append(f"## {name}\nnot found; run the matching suite.\n")
            continue
        md, fg = fn(d)
        parts += [md, figs_md(fg)]
        figs += fg
    (OUT / "RESULTS_LAB.md").write_text("\n".join(parts), encoding="utf-8")
    cards = "\n".join(f'<figure><a href="{html.escape(n)}"><img src="{html.escape(n)}" loading="lazy"></a><figcaption>{html.escape(n[:-4])}</figcaption></figure>' for n in sorted(set(figs)))
    (FIGS / "index.html").write_text("<!doctype html><meta charset=utf-8><title>CivicMind lab figures</title><style>body{font-family:sans-serif;margin:16px}"
                                     "figure{display:inline-block;width:48%;margin:0 0 12px;vertical-align:top}img{width:100%}figcaption{font-size:12px;color:#555}</style>"
                                     f"<h1>CivicMind lab figures</h1>{cards}", encoding="utf-8")
    log(f"wrote {OUT / 'RESULTS_LAB.md'} and {FIGS / 'index.html'} ({len(set(figs))} figures)")


if __name__ == "__main__":
    main()
