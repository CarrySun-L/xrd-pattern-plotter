---
name: xrd-pattern-plotter
description: Batch-read XRD txt/csv files and generate publication-ready XRD patterns with automatic cleaning, optional normalization, stacked offsets, consistent journal styling, SVG/PDF/PNG exports, processed data, and a markdown report. Use when Codex needs to plot one or many XRD patterns from raw two-column diffraction data, support sample_labels.csv ordering, optional reference_peaks.csv phase markers, and preserve raw data without smoothing or baseline correction by default.
---

# XRD Pattern Plotter

Use this skill to turn one or more raw XRD `txt` or `csv` files into reproducible, journal-style XRD figures. Prioritize reproducibility, raw-data preservation, and clean scientific typography.

## Default Project Layout

Use this working directory unless the user specifies another path:

```text
D:\Codex\Research_Figure_Workflow\04_数据图\XRD\
  raw_data\
  processed_data\
  scripts\
  output\
  report\
```

The reusable plotting script is:

```text
D:\Codex\Research_Figure_Workflow\04_数据图\XRD\scripts\plot_xrd.py
```

## Workflow

1. Ask the user to place raw XRD `txt` or `csv` files in `raw_data`.
2. If the user provides labels or order, use `raw_data\sample_labels.csv`.
3. If the user provides phase markers, use `raw_data\reference_peaks.csv`.
4. Open `scripts\plot_xrd.py` and adjust only the parameter block unless deeper customization is requested.
5. Run the script from the XRD directory or by absolute path.
6. Confirm that the script produced processed data, SVG, PDF, PNG, and report outputs.
7. Review `report\xrd_plot_report.md` for warnings before saying the figure is publication-ready.

## Input Rules

- Accept `.txt` and `.csv`.
- Detect the first two valid numeric columns as `2theta` and `intensity`.
- Skip headers, comments, blank rows, non-numeric rows, malformed rows, and extra columns.
- Recognize whitespace, tab, and comma delimiters.
- Use the cleaned filename as the default legend label.
- Preserve raw files exactly. Do not modify or overwrite `raw_data`.

## Preprocessing Rules

- Save cleaned data into `processed_data`.
- Remove non-numeric rows, empty rows, duplicate invalid rows, negative or non-finite intensity rows, and non-finite `2theta` rows.
- Do not smooth or baseline-correct by default.
- Normalize by default to `0-1` unless the user asks for `0-100` or raw intensity.
- If smoothing or baseline correction is enabled, report the method and parameters.
- Never change peak positions or manually move `2theta` values.

## Plotting Rules

- Use `2θ / degree` as the x-axis label.
- Use `Intensity / a.u.` as the y-axis label.
- Plot multiple patterns as vertically offset stacked curves by default.
- Order curves from bottom to top according to file order or `sample_labels.csv`.
- Use these automatic offsets:
  - `n <= 3`: `offset = 1.1`
  - `4 <= n <= 6`: `offset = 0.9`
  - `7 <= n <= 10`: `offset = 0.7`
  - `n > 10`: `offset = 0.55` and warn that split panels or representative samples are recommended.
- For `n = 1`, draw a single XRD curve without artificial stacking.
- For `n = 2-4`, use moderate offset and standard line width.
- For `n = 5-8`, reduce offset and line width for compact layout.
- For `n > 8`, keep the overview possible but warn the user.
- Keep figure dimensions, axes, fonts, line widths, and legend style consistent across all group counts.

## Journal Style

- Default single-column width should be about 85 mm.
- Default double-column width should be about 170 mm.
- Export `SVG`, `PDF`, and `PNG` at 600 dpi.
- Use Arial or Helvetica for English figures; use Microsoft YaHei or Source Han Sans for Chinese labels.
- Use axis line width around `0.8-1.0 pt`.
- Use curve line width around `1.0-1.5 pt`, automatically reduced for many samples.
- Use legend font around `7-9 pt`.
- Use axis font around `8-10 pt`.
- Use a white background.
- Do not use decorative backgrounds, grids, shadows, or 3D effects.
- Use restrained colors. For many samples, prefer grayscale or a continuous colormap.

## Labels and Reference Peaks

- Default labels come from filenames.
- Clean filename suffixes such as `.txt`, `.csv`, `_raw`, `_xrd`, and repeated separators.
- If `sample_labels.csv` exists, use it to customize sample labels and order.
- Prefer right-end direct labels for stacked plots when they do not collide with peaks.
- Place legends outside the right edge or in the upper right when direct labels are disabled.
- Do not add PDF card numbers or phase labels unless `reference_peaks.csv` is provided.
- If `reference_peaks.csv` is provided, draw short vertical markers and phase labels without obscuring sample peaks.

## Required Outputs Per Run

Each run should create or overwrite:

```text
scripts\plot_xrd.py
processed_data\cleaned_xrd_data.csv
processed_data\cleaned_<sample>.csv
output\xrd_patterns.svg
output\xrd_patterns.pdf
output\xrd_patterns.png
report\xrd_plot_report.md
```

## Report Requirements

The report must include:

- files read
- data-point count for each file
- whether normalization was used
- whether smoothing or baseline correction was used
- abnormal data or parse warnings
- final figure size
- exported file paths
- legend labels
- journal-style compliance check
- items requiring user confirmation

## Forbidden Actions

- Do not overwrite raw data.
- Do not smooth or baseline-correct by default.
- Do not manually move peaks.
- Do not alter `2theta` values for aesthetic reasons.
- Do not delete true peaks to improve appearance.
- Do not output only PNG.
- Do not create redundant names such as `new`, `final`, `revised`, or `v2`.
- When the user asks to redo, overwrite existing outputs by default.

