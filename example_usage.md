# Example Usage

## 1. Single XRD Pattern

Place one file in `raw_data`:

```text
raw_data\slag_sample.txt
```

Run:

```powershell
cd D:\Codex\Research_Figure_Workflow\04_数据图\XRD
py scripts\plot_xrd.py
```

Expected outputs:

```text
processed_data\cleaned_slag_sample.csv
processed_data\cleaned_xrd_data.csv
output\xrd_patterns.svg
output\xrd_patterns.pdf
output\xrd_patterns.png
report\xrd_plot_report.md
```

The figure contains one XRD curve with `slag_sample` as the default label.

## 2. Five Stacked XRD Patterns

Place five files in `raw_data`:

```text
raw_data\sample_1.txt
raw_data\sample_2.txt
raw_data\sample_3.txt
raw_data\sample_4.txt
raw_data\sample_5.txt
```

Optional custom order and labels:

```csv
filename,label,order
sample_1.txt,0 min,1
sample_2.txt,10 min,2
sample_3.txt,30 min,3
sample_4.txt,60 min,4
sample_5.txt,120 min,5
```

Run:

```powershell
cd D:\Codex\Research_Figure_Workflow\04_数据图\XRD
py scripts\plot_xrd.py
```

The script detects `n = 5`, uses a compact stacked offset, reduces line width, and labels samples from bottom to top.

## 3. XRD Pattern With Reference Peaks

Place XRD files in `raw_data`, then create:

```text
raw_data\reference_peaks.csv
```

Example:

```csv
position,label,phase
29.4,Calcite,Calcite
39.4,Calcite,Calcite
43.1,Periclase,Periclase
```

Run:

```powershell
cd D:\Codex\Research_Figure_Workflow\04_数据图\XRD
py scripts\plot_xrd.py
```

The figure includes short vertical reference markers and phase labels. No PDF card number is added unless the user includes it in the label.

