"""Matplotlib helpers shared by all suites. One consistent look: colour = model family, colour-blind-safe palette."""
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

from lab.util import FIGS  # noqa: E402

FAMILY = {  # Okabe-Ito
    "baseline": "#999999", "classic": "#0072B2", "embedding": "#56B4E9", "finetuned": "#009E73",
    "frozen": "#56B4E9", "zeroshot": "#E69F00", "llm": "#D55E00", "hybrid": "#CC79A7", "boosting": "#009E73", "linear": "#0072B2",
}
plt.rcParams.update({"figure.dpi": 110, "savefig.dpi": 150, "axes.spines.top": False, "axes.spines.right": False,
                     "axes.grid": True, "grid.alpha": 0.25, "font.size": 9, "axes.titlesize": 11, "axes.titleweight": "normal"})


def _save(fig, name: str) -> str:
    fig.tight_layout()
    p = FIGS / f"{name}.png"
    fig.savefig(p, bbox_inches="tight")
    plt.close(fig)
    return p.name


def legend_for(ax, families: set[str], loc="lower right") -> None:
    from matplotlib.patches import Patch
    ax.legend(handles=[Patch(color=FAMILY[f], label=f) for f in FAMILY if f in families], fontsize=7, loc=loc, frameon=False)


def bars_with_ci(rows: list[dict], title: str, name: str, xlabel: str = "Accuracy", baseline: str | None = None, xmin: float | None = None) -> str:
    """rows: [{name, value, lo, hi, family}] -> horizontal bars sorted by value, whiskers = 95% CI, dashed line = baseline."""
    rows = sorted(rows, key=lambda r: r["value"])
    fig, ax = plt.subplots(figsize=(7.5, 0.38 * len(rows) + 1.4))
    y = np.arange(len(rows))
    ax.barh(y, [r["value"] for r in rows], color=[FAMILY.get(r.get("family", "classic"), "#0072B2") for r in rows], height=0.65)
    lo = [r["value"] - r["lo"] if r.get("lo") is not None else 0 for r in rows]
    hi = [r["hi"] - r["value"] if r.get("hi") is not None else 0 for r in rows]
    ax.errorbar([r["value"] for r in rows], y, xerr=[lo, hi], fmt="none", ecolor="black", elinewidth=0.8, capsize=2)
    for i, r in enumerate(rows):
        ax.text(min(r["value"] + (hi[i] or 0) + 0.004, 1.0), i, f"{r['value']:.3f}", va="center", fontsize=7)
    if baseline:
        b = next((r["value"] for r in rows if r["name"] == baseline), None)
        if b is not None:
            ax.axvline(b, color="black", ls="--", lw=0.8)
    ax.set_yticks(y, [r["name"] for r in rows])
    ax.set_xlabel(xlabel + (f"   (dashed line = {baseline}, whiskers = 95% CI)" if baseline else "   (whiskers = 95% CI)"))
    ax.set_title(title)
    if xmin is not None:
        ax.set_xlim(xmin, 1.02)
    legend_for(ax, {r.get("family", "classic") for r in rows})
    return _save(fig, name)


def gain_chart(rows: list[dict], baseline: str, title: str, name: str, unit: str = "accuracy points") -> str:
    """Change versus a baseline model: green = gained, red = lost. rows: [{name, value}] (higher is better)."""
    base = next(r["value"] for r in rows if r["name"] == baseline)
    d = sorted([(r["name"], 100 * (r["value"] - base)) for r in rows if r["name"] != baseline], key=lambda t: t[1])
    fig, ax = plt.subplots(figsize=(7, 0.34 * len(d) + 1.3))
    ax.barh([n for n, _ in d], [v for _, v in d], color=["#009E73" if v >= 0 else "#D55E00" for _, v in d], height=0.65)
    for i, (_, v) in enumerate(d):
        ax.text(v + (0.15 if v >= 0 else -0.15), i, f"{v:+.1f}", va="center", ha="left" if v >= 0 else "right", fontsize=7)
    ax.axvline(0, color="black", lw=0.8)
    ax.set_xlabel(f"Gain or loss vs {baseline} ({unit})")
    ax.set_title(title)
    return _save(fig, name)


def loss_curves(hist: dict[str, dict], title: str, name: str, metric: str = "val_acc", metric_label: str = "Validation accuracy") -> str:
    """hist: {model: {train_loss:[], val_loss:[], <metric>:[]}} -> left: loss (solid train, dashed val); right: validation metric."""
    fig, (a, b) = plt.subplots(1, 2, figsize=(10, 3.8))
    cmap = plt.get_cmap("tab10")
    for i, (m, h) in enumerate(hist.items()):
        c = cmap(i % 10)
        ep = np.arange(1, len(h.get("train_loss", [])) + 1)
        if len(ep):
            a.plot(ep, h["train_loss"], color=c, lw=1.4, label=m)
        if h.get("val_loss"):
            a.plot(np.arange(1, len(h["val_loss"]) + 1), h["val_loss"], color=c, lw=1.4, ls="--")
        if h.get(metric):
            b.plot(np.arange(1, len(h[metric]) + 1), h[metric], color=c, lw=1.4, marker="o", ms=2.5, label=m)
    a.set_title("Loss per epoch (solid = train, dashed = validation)")
    a.set_xlabel("Epoch")
    a.set_ylabel("Loss")
    b.set_title(metric_label + " per epoch")
    b.set_xlabel("Epoch")
    b.set_ylabel(metric_label)
    a.legend(fontsize=7, frameon=False)
    fig.suptitle(title, y=1.02, fontsize=11)
    return _save(fig, name)


def learning_curves(curves: dict[str, dict], title: str, name: str, ylabel: str = "Accuracy") -> str:
    """curves: {model: {frac:[...], mean:[...], std:[...]}} -> metric vs share of training data used."""
    fig, ax = plt.subplots(figsize=(6.5, 4))
    for i, (m, c) in enumerate(curves.items()):
        mean, std, x = np.array(c["mean"]), np.array(c["std"]), np.array(c["frac"]) * 100
        ax.plot(x, mean, marker="o", ms=3, label=m, color=plt.get_cmap("tab10")(i % 10))
        ax.fill_between(x, mean - std, mean + std, alpha=0.15, color=plt.get_cmap("tab10")(i % 10))
    ax.set_xlabel("Training data used (%)")
    ax.set_ylabel(ylabel)
    ax.set_title(title)
    ax.legend(fontsize=7, frameon=False)
    return _save(fig, name)


def confusion_grid(cms: dict[str, list], classes: list[str], title: str, name: str, cols: int = 3) -> str:
    n = len(cms)
    rows = int(np.ceil(n / cols))
    fig, axes = plt.subplots(rows, cols, figsize=(3.6 * cols, 3.4 * rows), squeeze=False)
    for ax in axes.ravel():
        ax.axis("off")
    for ax, (m, cm) in zip(axes.ravel(), cms.items(), strict=False):
        cm = np.array(cm)
        norm = cm / np.maximum(cm.sum(1, keepdims=True), 1)
        ax.axis("on")
        ax.grid(False)
        ax.imshow(norm, cmap="Blues", vmin=0, vmax=1)
        ax.set_xticks(range(len(classes)), classes, rotation=45, ha="right", fontsize=7)
        ax.set_yticks(range(len(classes)), classes, fontsize=7)
        for i in range(len(classes)):
            for j in range(len(classes)):
                ax.text(j, i, int(cm[i, j]), ha="center", va="center", fontsize=7, color="white" if norm[i, j] > 0.55 else "black")
        ax.set_title(m, fontsize=9)
        ax.set_xlabel("Predicted", fontsize=7)
        ax.set_ylabel("True", fontsize=7)
    fig.suptitle(title, y=1.0, fontsize=11)
    return _save(fig, name)


def calibration_plot(rel: dict[str, dict], title: str, name: str) -> str:
    """rel: {model: {ece, bins:[{conf, acc, n}]}} -> reliability diagram; the diagonal is perfect calibration."""
    fig, ax = plt.subplots(figsize=(5, 4.6))
    ax.plot([0, 1], [0, 1], color="black", ls="--", lw=0.8)
    for i, (m, r) in enumerate(rel.items()):
        ax.plot([b["conf"] for b in r["bins"]], [b["acc"] for b in r["bins"]], marker="o", ms=3, lw=1.2,
                color=plt.get_cmap("tab10")(i % 10), label=f"{m} (ECE {r['ece']:.3f})")
    ax.set_xlabel("Confidence")
    ax.set_ylabel("Accuracy")
    ax.set_title(title)
    ax.legend(fontsize=7, frameon=False)
    return _save(fig, name)


def pareto(points: list[dict], title: str, name: str, xlabel: str = "Milliseconds per item (log scale)", ylabel: str = "Accuracy") -> str:
    """points: [{name, x, y, family}] -> accuracy vs cost; the line joins the non-dominated models (the frontier)."""
    fig, ax = plt.subplots(figsize=(7, 4.6))
    for p in points:
        ax.scatter(p["x"], p["y"], color=FAMILY.get(p.get("family", "classic"), "#0072B2"), s=34, zorder=3)
        ax.annotate(p["name"], (p["x"], p["y"]), fontsize=6.5, xytext=(3, 3), textcoords="offset points")
    pts = sorted(points, key=lambda p: p["x"])
    front, best = [], -1
    for p in pts:
        if p["y"] > best:
            front.append(p)
            best = p["y"]
    ax.plot([p["x"] for p in front], [p["y"] for p in front], color="black", lw=0.8, ls=":", zorder=2)
    ax.set_xscale("log")
    ax.set_xlabel(xlabel)
    ax.set_ylabel(ylabel)
    ax.set_title(title)
    legend_for(ax, {p.get("family", "classic") for p in points}, loc="lower left")
    return _save(fig, name)


def hybrid_sweep(sweeps: dict[str, dict], title: str, name: str) -> str:
    """sweeps: {label: {points:[{llm_call_rate, accuracy}], local:acc, llm:acc}} -> accuracy vs share of items sent to the LLM."""
    fig, ax = plt.subplots(figsize=(6.5, 4.2))
    for i, (lab, s) in enumerate(sweeps.items()):
        c = plt.get_cmap("tab10")(i % 10)
        pts = sorted(s["points"], key=lambda p: p["llm_call_rate"])
        ax.plot([p["llm_call_rate"] * 100 for p in pts], [p["accuracy"] for p in pts], marker="o", ms=3, color=c, label=f"hybrid: {lab}")
        ax.axhline(s["local"], color=c, ls=":", lw=0.8)
    first = next(iter(sweeps.values()))
    ax.axhline(first["llm"], color="#D55E00", ls="--", lw=1, label="LLM only")
    ax.set_xlabel("Items sent to the LLM (%)")
    ax.set_ylabel("Accuracy")
    ax.set_title(title)
    ax.legend(fontsize=7, frameon=False)
    return _save(fig, name)


def line_compare(x, series: dict[str, list], title: str, name: str, ylabel: str, actual: str | None = "Actual") -> str:
    fig, ax = plt.subplots(figsize=(9, 3.8))
    for i, (m, v) in enumerate(series.items()):
        ax.plot(x, v, label=m, lw=2.2 if m == actual else 1.2, color="black" if m == actual else plt.get_cmap("tab10")(i % 10))
    ax.set_ylabel(ylabel)
    ax.set_title(title)
    ax.legend(fontsize=7, frameon=False, ncol=3)
    return _save(fig, name)


def scatter_pred(y, p, title: str, name: str, xlabel: str, ylabel: str) -> str:
    fig, ax = plt.subplots(figsize=(4.8, 4.6))
    ax.scatter(y, p, s=6, alpha=0.35, color="#0072B2")
    m = max(np.max(y), np.max(p))
    ax.plot([0, m], [0, m], color="black", ls="--", lw=0.8)
    ax.set_xlabel(xlabel)
    ax.set_ylabel(ylabel)
    ax.set_title(title)
    return _save(fig, name)


def importance(names: list[str], vals, title: str, name: str, top: int = 15) -> str:
    order = np.argsort(vals)[::-1][:top][::-1]
    fig, ax = plt.subplots(figsize=(6, 0.3 * len(order) + 1.2))
    ax.barh([names[i] for i in order], [vals[i] for i in order], color="#009E73")
    ax.set_title(title)
    return _save(fig, name)


def grouped_bars(groups: dict[str, dict[str, float]], title: str, name: str, ylabel: str = "Accuracy", ylim=None) -> str:
    """groups: {x_label: {series: value}} -> side-by-side bars (e.g. in-style vs code-mixed per model)."""
    xs = list(groups)
    series = list(next(iter(groups.values())))
    w = 0.8 / max(1, len(series))
    fig, ax = plt.subplots(figsize=(max(7, 0.7 * len(xs) + 2), 4.2))
    for j, s in enumerate(series):
        ax.bar(np.arange(len(xs)) + j * w - 0.4 + w / 2, [groups[x].get(s, np.nan) for x in xs], width=w, label=s, color=plt.get_cmap("tab10")(j % 10))
    ax.set_xticks(range(len(xs)), xs, rotation=40, ha="right", fontsize=7)
    ax.set_ylabel(ylabel)
    ax.set_title(title)
    if ylim:
        ax.set_ylim(*ylim)
    ax.legend(fontsize=7, frameon=False)
    return _save(fig, name)
