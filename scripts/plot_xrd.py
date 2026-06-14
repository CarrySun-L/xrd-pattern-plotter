from __future__ import annotations

import math
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Iterable

import matplotlib as mpl
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd


# =========================
# User-editable parameters
# =========================
input_dir = Path(r"D:\Codex\Research_Figure_Workflow\04_数据图\XRD\raw_data")
processed_dir = Path(r"D:\Codex\Research_Figure_Workflow\04_数据图\XRD\processed_data")
output_dir = Path(r"D:\Codex\Research_Figure_Workflow\04_数据图\XRD\output")
report_dir = Path(r"D:\Codex\Research_Figure_Workflow\04_数据图\XRD\report")

normalize = True
normalize_target = "0-1"  # "0-1" or "0-100"
baseline_correction = False
smooth = False
smooth_window = 7
smooth_method = "rolling_mean"

offset_mode = "auto"  # "auto" or numeric value such as 0.9
figure_width = "single"  # "single", "double", or width in inches
figure_height = "auto"  # "auto" or height in inches
dpi = 600
xlim = None  # None or tuple, e.g. (5, 80)
ylim = None  # None or tuple
label_mode = "direct"  # "direct" or "legend"
color_mode = "auto"  # "auto", "grayscale", "color"
reference_peaks_file = input_dir / "reference_peaks.csv"
sample_labels_file = input_dir / "sample_labels.csv"


@dataclass
class SampleRecord:
    filename: str
    label: str
    order: int
    path: Path
    data: pd.DataFrame
    warnings: list[str] = field(default_factory=list)
    removed_rows: int = 0


def clean_sample_name(path: Path) -> str:
    name = path.stem
    name = re.sub(r"(?i)(_raw|_xrd|xrd_|raw_)", "", name)
    name = re.sub(r"[_\-]+", " ", name)
    name = re.sub(r"\s+", " ", name).strip()
    return name or path.stem


def numeric_tokens(line: str) -> list[float]:
    line = line.strip().replace(",", " ")
    if not line:
        return []
    if line.startswith(("#", "//", ";", "%")):
        return []
    tokens = re.split(r"[\s\t]+", line)
    values: list[float] = []
    for token in tokens:
        token = token.strip()
        if not token:
            continue
        token = token.replace("−", "-")
        try:
            value = float(token)
        except ValueError:
            continue
        if math.isfinite(value):
            values.append(value)
        if len(values) >= 2:
            break
    return values


def read_xrd_file(path: Path) -> tuple[pd.DataFrame, int, list[str]]:
    rows = []
    total_lines = 0
    warnings: list[str] = []
    with path.open("r", encoding="utf-8", errors="ignore") as handle:
        for line in handle:
            total_lines += 1
            vals = numeric_tokens(line)
            if len(vals) >= 2:
                rows.append(vals[:2])

    if not rows:
        raise ValueError(f"No valid two-column numeric XRD data found in {path.name}")

    df = pd.DataFrame(rows, columns=["2theta", "intensity"])
    before = len(df)
    df = df.replace([np.inf, -np.inf], np.nan).dropna()
    df = df.drop_duplicates()
    df = df[(df["2theta"].astype(float).between(-10, 180)) & (df["intensity"].astype(float) >= 0)]
    df = df.sort_values("2theta").reset_index(drop=True)
    removed = total_lines - len(df)

    if len(df) < 10:
        warnings.append("Very few valid data points were found.")
    if before != len(df):
        warnings.append(f"{before - len(df)} duplicated, invalid, or obvious-error rows were removed after parsing.")
    if df["2theta"].duplicated().any():
        warnings.append("Duplicate 2theta values remain after cleaning.")

    return df, removed, warnings


def load_sample_labels() -> dict[str, tuple[str, int]]:
    if not sample_labels_file.exists():
        return {}
    labels = pd.read_csv(sample_labels_file)
    required = {"filename", "label"}
    if not required.issubset(labels.columns):
        raise ValueError("sample_labels.csv must include at least filename and label columns.")
    mapping: dict[str, tuple[str, int]] = {}
    for idx, row in labels.iterrows():
        filename = str(row["filename"]).strip()
        label = str(row["label"]).strip()
        order = int(row["order"]) if "order" in labels.columns and pd.notna(row["order"]) else idx + 1
        mapping[filename] = (label, order)
    return mapping


def normalize_intensity(y: pd.Series) -> pd.Series:
    y = y.astype(float)
    ymin = y.min()
    ymax = y.max()
    if ymax == ymin:
        return pd.Series(np.zeros(len(y)), index=y.index)
    scaled = (y - ymin) / (ymax - ymin)
    if normalize_target == "0-100":
        scaled = scaled * 100.0
    return scaled


def apply_optional_processing(df: pd.DataFrame) -> tuple[pd.DataFrame, list[str]]:
    notes: list[str] = []
    out = df.copy()
    if baseline_correction:
        baseline = out["intensity"].rolling(window=max(3, smooth_window), min_periods=1, center=True).quantile(0.05)
        out["intensity"] = out["intensity"] - baseline
        out.loc[out["intensity"] < 0, "intensity"] = 0
        notes.append(f"Baseline correction enabled: rolling low-quantile window={smooth_window}.")
    if smooth:
        window = max(3, int(smooth_window))
        if window % 2 == 0:
            window += 1
        out["intensity"] = out["intensity"].rolling(window=window, min_periods=1, center=True).mean()
        notes.append(f"Smoothing enabled: {smooth_method}, window={window}.")
    if normalize:
        out["intensity"] = normalize_intensity(out["intensity"])
        notes.append(f"Intensity normalized to {normalize_target}.")
    else:
        notes.append("Intensity normalization disabled.")
    return out, notes


def discover_files() -> list[Path]:
    if not input_dir.exists():
        raise FileNotFoundError(f"Input folder does not exist: {input_dir}")
    files = sorted([p for p in input_dir.iterdir() if p.suffix.lower() in {".txt", ".csv"}])
    files = [p for p in files if p.name.lower() not in {"sample_labels.csv", "reference_peaks.csv"}]
    if not files:
        raise FileNotFoundError(f"No txt/csv XRD data files were found in {input_dir}")
    return files


def load_samples() -> tuple[list[SampleRecord], list[str]]:
    label_map = load_sample_labels()
    samples: list[SampleRecord] = []
    global_notes: list[str] = []

    for idx, path in enumerate(discover_files(), start=1):
        raw_df, removed, warnings = read_xrd_file(path)
        clean_df, notes = apply_optional_processing(raw_df)
        label, order = label_map.get(path.name, (clean_sample_name(path), idx))
        warnings.extend(notes)
        samples.append(SampleRecord(path.name, label, order, path, clean_df, warnings, removed))

    samples.sort(key=lambda s: (s.order, s.filename))
    ranges = [(float(s.data["2theta"].min()), float(s.data["2theta"].max())) for s in samples]
    if ranges:
        min_starts = {round(r[0], 3) for r in ranges}
        max_ends = {round(r[1], 3) for r in ranges}
        if len(min_starts) > 1 or len(max_ends) > 1:
            global_notes.append("Different files have different 2theta ranges. Confirm comparability before publication.")
    return samples, global_notes


def get_offset(n: int) -> tuple[float, str | None]:
    if offset_mode != "auto":
        return float(offset_mode), None
    if n <= 3:
        return 1.1, None
    if n <= 6:
        return 0.9, None
    if n <= 10:
        return 0.7, None
    return 0.55, "More than 10 patterns detected. Consider split panels or representative samples."


def get_line_width(n: int) -> float:
    if n <= 4:
        return 1.3
    if n <= 8:
        return 1.1
    return 0.9


def get_figure_size(n: int) -> tuple[float, float, str]:
    width_mm = 85 if figure_width == "single" else 170 if figure_width == "double" else float(figure_width) * 25.4
    width_in = width_mm / 25.4
    if figure_height == "auto":
        height_in = max(2.4, min(8.5, 1.8 + n * 0.38))
    else:
        height_in = float(figure_height)
    return width_in, height_in, f"{width_mm:.0f} mm x {height_in * 25.4:.0f} mm"


def get_colors(n: int):
    if color_mode == "grayscale" or (color_mode == "auto" and n > 8):
        return [str(v) for v in np.linspace(0.15, 0.65, n)]
    cmap = plt.get_cmap("tab10" if n <= 10 else "viridis")
    return [cmap(i / max(1, n - 1)) for i in range(n)]


def load_reference_peaks() -> pd.DataFrame | None:
    if not reference_peaks_file or not Path(reference_peaks_file).exists():
        return None
    ref = pd.read_csv(reference_peaks_file)
    if "position" not in ref.columns:
        raise ValueError("reference_peaks.csv must include a position column.")
    ref = ref.copy()
    ref["position"] = pd.to_numeric(ref["position"], errors="coerce")
    ref = ref.dropna(subset=["position"])
    if "label" not in ref.columns:
        ref["label"] = ref.get("phase", "")
    return ref


def save_processed_data(samples: Iterable[SampleRecord]) -> pd.DataFrame:
    processed_dir.mkdir(parents=True, exist_ok=True)
    combined = []
    for sample in samples:
        safe = re.sub(r"[^A-Za-z0-9_.-]+", "_", Path(sample.filename).stem).strip("_")
        out_file = processed_dir / f"cleaned_{safe}.csv"
        data = sample.data.copy()
        data.insert(0, "sample", sample.label)
        sample.data.to_csv(out_file, index=False)
        combined.append(data)
    combined_df = pd.concat(combined, ignore_index=True)
    combined_df.to_csv(processed_dir / "cleaned_xrd_data.csv", index=False)
    return combined_df


def plot_xrd(samples: list[SampleRecord], global_notes: list[str]) -> dict[str, Path | str | float]:
    mpl.rcParams.update({
        "font.family": "Arial",
        "axes.linewidth": 0.9,
        "axes.labelsize": 9,
        "xtick.labelsize": 8,
        "ytick.labelsize": 8,
        "legend.fontsize": 8,
        "pdf.fonttype": 42,
        "ps.fonttype": 42,
        "svg.fonttype": "none",
    })

    n = len(samples)
    offset, offset_warning = get_offset(n)
    if offset_warning:
        global_notes.append(offset_warning)
    width_in, height_in, size_label = get_figure_size(n)
    line_width = get_line_width(n)
    colors = get_colors(n)

    fig, ax = plt.subplots(figsize=(width_in, height_in))
    ref = load_reference_peaks()

    y_max = 0.0
    for i, sample in enumerate(samples):
        data = sample.data
        y_offset = 0 if n == 1 else i * offset
        y = data["intensity"].to_numpy(dtype=float) + y_offset
        ax.plot(data["2theta"], y, lw=line_width, color=colors[i], label=sample.label)
        y_max = max(y_max, float(np.nanmax(y)))
        if label_mode == "direct":
            x_last = float(data["2theta"].iloc[-1])
            y_last = float(y[-1])
            ax.text(x_last, y_last, f"  {sample.label}", va="center", ha="left", fontsize=8, color=colors[i])

    if ref is not None and not ref.empty:
        marker_height = max(0.08, y_max * 0.08)
        for _, row in ref.iterrows():
            xpos = float(row["position"])
            label = str(row.get("label", "")).strip()
            ax.vlines(xpos, -marker_height * 0.2, marker_height, color="0.35", lw=0.8)
            if label:
                ax.text(xpos, marker_height * 1.05, label, rotation=90, ha="center", va="bottom", fontsize=7, color="0.25")

    ax.set_xlabel("2θ / degree")
    ax.set_ylabel("Intensity / a.u.")
    ax.set_facecolor("white")
    fig.patch.set_facecolor("white")
    ax.grid(False)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.tick_params(axis="y", length=0, labelleft=False)

    if xlim is not None:
        ax.set_xlim(xlim)
    else:
        all_x = pd.concat([s.data["2theta"] for s in samples])
        pad = max(0.5, 0.01 * (all_x.max() - all_x.min()))
        ax.set_xlim(float(all_x.min() - pad), float(all_x.max() + pad))

    if ylim is not None:
        ax.set_ylim(ylim)
    else:
        ax.set_ylim(-0.08 * max(1.0, y_max), y_max + max(0.25, 0.18 * max(1.0, y_max)))

    if label_mode == "legend":
        ax.legend(frameon=False, loc="upper left", bbox_to_anchor=(1.02, 1.0), borderaxespad=0)

    fig.tight_layout()
    output_dir.mkdir(parents=True, exist_ok=True)
    svg_path = output_dir / "xrd_patterns.svg"
    pdf_path = output_dir / "xrd_patterns.pdf"
    png_path = output_dir / "xrd_patterns.png"
    fig.savefig(svg_path, bbox_inches="tight")
    fig.savefig(pdf_path, bbox_inches="tight")
    fig.savefig(png_path, dpi=dpi, bbox_inches="tight")
    plt.close(fig)
    return {
        "svg": svg_path,
        "pdf": pdf_path,
        "png": png_path,
        "offset": offset,
        "line_width": line_width,
        "figure_size": size_label,
    }


def write_report(samples: list[SampleRecord], global_notes: list[str], outputs: dict[str, Path | str | float]) -> None:
    report_dir.mkdir(parents=True, exist_ok=True)
    lines = [
        "# XRD Plot Report",
        "",
        "## Files Read",
        "",
    ]
    for sample in samples:
        lines.append(f"- `{sample.filename}`: {len(sample.data)} points, label `{sample.label}`")
    lines.extend([
        "",
        "## Processing",
        "",
        f"- Normalization: {'enabled' if normalize else 'disabled'}",
        f"- Normalization target: {normalize_target if normalize else 'not applied'}",
        f"- Smoothing: {'enabled' if smooth else 'disabled'}",
        f"- Baseline correction: {'enabled' if baseline_correction else 'disabled'}",
        f"- Offset mode: {offset_mode}",
        f"- Applied offset: {outputs['offset']}",
        f"- Applied line width: {outputs['line_width']} pt",
        "",
        "## Abnormal Data and Warnings",
        "",
    ])
    any_warning = False
    for sample in samples:
        if sample.removed_rows or sample.warnings:
            any_warning = True
            lines.append(f"- `{sample.filename}`: removed or skipped rows estimate = {sample.removed_rows}")
            for warning in sample.warnings:
                lines.append(f"  - {warning}")
    for note in global_notes:
        any_warning = True
        lines.append(f"- {note}")
    if not any_warning:
        lines.append("- No major abnormal data warnings.")

    lines.extend([
        "",
        "## Figure",
        "",
        f"- Final figure size: {outputs['figure_size']}",
        "- X-axis: `2θ / degree`",
        "- Y-axis: `Intensity / a.u.`",
        "- Background: white",
        "- Grid: disabled",
        "- Decorative effects: disabled",
        "",
        "## Exported Files",
        "",
        f"- SVG: `{outputs['svg']}`",
        f"- PDF: `{outputs['pdf']}`",
        f"- PNG: `{outputs['png']}`",
        f"- Combined cleaned data: `{processed_dir / 'cleaned_xrd_data.csv'}`",
        "",
        "## Legend Labels",
        "",
    ])
    for sample in samples:
        lines.append(f"- `{sample.filename}` -> `{sample.label}`")

    journal_ok = not smooth and not baseline_correction
    lines.extend([
        "",
        "## Journal-Style Check",
        "",
        f"- SVG/PDF/PNG outputs generated: yes",
        f"- PNG dpi: {dpi}",
        "- Font style: Arial fallback configured",
        "- Axis line width: 0.9 pt",
        "- No grid, shadow, 3D effect, or colored background",
        f"- Smoothing and baseline correction disabled by default: {'yes' if journal_ok else 'no'}",
        "",
        "## Needs User Confirmation",
        "",
    ])
    if len(samples) > 10:
        lines.append("- More than 10 patterns are included. Confirm whether split panels are preferred.")
    if global_notes:
        for note in global_notes:
            lines.append(f"- {note}")
    else:
        lines.append("- Confirm that sample order and labels are correct before submission.")

    (report_dir / "xrd_plot_report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> None:
    processed_dir.mkdir(parents=True, exist_ok=True)
    output_dir.mkdir(parents=True, exist_ok=True)
    report_dir.mkdir(parents=True, exist_ok=True)

    samples, global_notes = load_samples()
    save_processed_data(samples)
    outputs = plot_xrd(samples, global_notes)
    write_report(samples, global_notes, outputs)
    print("XRD plotting complete.")
    print(f"SVG: {outputs['svg']}")
    print(f"PDF: {outputs['pdf']}")
    print(f"PNG: {outputs['png']}")
    print(f"Report: {report_dir / 'xrd_plot_report.md'}")


if __name__ == "__main__":
    main()

