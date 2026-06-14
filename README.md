# xrd-pattern-plotter

`xrd-pattern-plotter` is a Codex Skill and reusable Python workflow for generating publication-ready XRD patterns from one or many `txt` or `csv` files.

It reads raw diffraction exports, cleans malformed rows, normalizes intensity, draws vertically offset stacked patterns, exports `SVG`, `PDF`, and 600 dpi `PNG`, and writes a reproducibility report.

## What It Does

- Batch-read XRD `txt` and `csv` files.
- Detect the first two valid numeric columns as `2theta` and `intensity`.
- Skip headers, comment lines, blank rows, invalid characters, and extra columns.
- Preserve raw data without overwriting `raw_data`.
- Save cleaned data into `processed_data`.
- Normalize intensity to `0-1` by default.
- Draw single-pattern or multi-pattern stacked XRD plots.
- Use journal-style axes, fonts, line widths, white background, and restrained colors.
- Export `output/xrd_patterns.svg`, `output/xrd_patterns.pdf`, and `output/xrd_patterns.png`.
- Generate `report/xrd_plot_report.md`.

## Repository Contents

```text
xrd-pattern-plotter/
  SKILL.md
  README.md
  example_usage.md
  agents/openai.yaml
  scripts/plot_xrd.py
  templates/sample_labels.csv
  templates/reference_peaks.csv
```

## Python Dependencies

```powershell
py -m pip install --user pandas numpy matplotlib
```

The script intentionally uses only:

- `pandas`
- `numpy`
- `matplotlib`

It does not use `seaborn`.

## Recommended Working Folder

Create or use:

```text
D:\Codex\Research_Figure_Workflow\04_数据图\XRD\
  raw_data\
  processed_data\
  scripts\
  output\
  report\
```

Copy `scripts/plot_xrd.py` from this Skill into the working folder:

```text
D:\Codex\Research_Figure_Workflow\04_数据图\XRD\scripts\plot_xrd.py
```

## Input Data Format

Place raw files in:

```text
raw_data\
```

Supported files:

- `.txt`
- `.csv`

Typical data:

```text
2theta intensity
5.000 120
5.020 123
5.040 118
```

The reader accepts whitespace, tab, and comma delimiters. If a file contains more than two columns, the first two valid numeric values in each row are used.

## How To Run

```powershell
cd D:\Codex\Research_Figure_Workflow\04_数据图\XRD
py scripts\plot_xrd.py
```

The script has a user-editable parameter block at the top:

- `input_dir`
- `output_dir`
- `normalize`
- `offset_mode`
- `figure_width`
- `figure_height`
- `dpi`
- `xlim`
- `ylim`
- `label_mode`
- `color_mode`
- `reference_peaks_file`

## Custom Sample Labels

To control sample names and plotting order, place `sample_labels.csv` in `raw_data`.

Template:

```csv
filename,label,order
sample_1.txt,Raw slag,1
sample_2.txt,Carbonated slag,2
```

`filename` must match the raw data filename. `order` controls bottom-to-top order in stacked plots.

## Reference Peaks

To add standard phase markers, place `reference_peaks.csv` in `raw_data`.

Template:

```csv
position,label,phase
29.4,Calcite,Calcite
39.4,Calcite,Calcite
```

The script draws short vertical markers and phase labels. It does not add PDF card numbers unless you include them in the label.

## Output Files

Each run creates or overwrites:

```text
processed_data\cleaned_xrd_data.csv
processed_data\cleaned_<sample>.csv
output\xrd_patterns.svg
output\xrd_patterns.pdf
output\xrd_patterns.png
report\xrd_plot_report.md
```

## Scientific Safety Rules

- Raw files are never overwritten.
- Smoothing and baseline correction are disabled by default.
- `2theta` values are never changed for aesthetic reasons.
- True peaks are not deleted to improve appearance.
- Redundant names such as `final`, `new`, `revised`, and `v2` are avoided.

## License

MIT
