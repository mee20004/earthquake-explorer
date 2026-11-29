import argparse
import calendar
from pathlib import Path
import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd


ROOT = Path(__file__).resolve().parent
DEPTH_GROUPS = ["Shallow", "Intermediate", "Deep"]


def load_catalog(path):
    frame = pd.read_csv(path)
    required = {"time", "mag", "depth"}
    missing = required - set(frame.columns)
    if missing:
        raise ValueError("Missing columns: " + ", ".join(sorted(missing)))
    return frame


def clean_catalog(frame):
    data = frame.copy()
    original_count = len(data)
    # Bad dates and numbers become missing values instead of stopping the program.
    data["time"] = pd.to_datetime(data["time"], errors="coerce", utc=True, format="mixed")
    for column in ["mag", "depth"]:
        data[column] = pd.to_numeric(data[column], errors="coerce")
        data[column] = data[column].replace([float("inf"), -float("inf")], float("nan"))
    data = data.dropna(subset=["time", "mag"])
    invalid_rows = original_count - len(data)
    in_year = (data["time"] >= "2025-01-01") & (data["time"] < "2026-01-01")
    in_scope = in_year & (data["mag"] >= 4.5)
    if "type" in data.columns:
        in_scope = in_scope & data["type"].eq("earthquake")
    outside_scope = int((~in_scope).sum())
    data = data.loc[in_scope].copy()
    duplicate_count = 0
    if "id" in data.columns:
        # A repeated event ID should only count once. Missing IDs stay separate.
        duplicates = data["id"].notna() & data["id"].duplicated(keep="first")
        duplicate_count = int(duplicates.sum())
        data = data.loc[~duplicates].copy()
    if data.empty:
        raise ValueError("No valid 2025 earthquakes with magnitude 4.5 or higher were found.")
    audit = {
        "Input rows": original_count,
        "Missing or invalid date/magnitude": invalid_rows,
        "Outside the year, magnitude, or event type": outside_scope,
        "Repeated event IDs removed": duplicate_count,
        "Earthquakes included": len(data),
    }
    return data, audit


def monthly_counts(data):
    counts = data.groupby(data["time"].dt.month).size()
    # Include all twelve months, even if one has no earthquakes.
    counts = counts.reindex(range(1, 13), fill_value=0)
    return pd.DataFrame({
        "Month": [calendar.month_name[number] for number in counts.index],
        "Earthquakes": counts.to_numpy(),
    })


def depth_summary(data):
    # A missing depth does not stop an earthquake from counting in its month.
    usable = data.loc[data["depth"].between(0, 700)].copy()
    excluded = len(data) - len(usable)
    usable["Depth group"] = pd.cut(
        usable["depth"], bins=[0, 70, 300, 700],
        labels=DEPTH_GROUPS, include_lowest=True, right=True,
    )
    summary = usable.groupby("Depth group", observed=False)["mag"].agg(
        Earthquakes="count", **{"Average magnitude": "mean"},
    )
    summary = summary.reindex(DEPTH_GROUPS).reset_index()
    return summary, excluded


def make_report(months, depths, audit, excluded):
    largest = int(months["Earthquakes"].max())
    leaders = months.loc[months["Earthquakes"] == largest, "Month"].tolist()
    ranked_depths = depths.dropna(subset=["Average magnitude"]).sort_values(
        "Average magnitude", ascending=False,
    )
    lines = [
        "EARTHQUAKE EXPLORER", "2025 worldwide earthquakes, magnitude 4.5 or higher (UTC)", "",
        "Data checks:", *[f"  {name}: {value:,}" for name, value in audit.items()], "",
        "Question 1: Which months had the most earthquakes?",
        months.to_string(index=False),
        f"Answer: {', '.join(leaders)} had the most, with {largest:,} earthquakes.", "",
        "Question 2: How does average magnitude compare by depth?",
        depths.to_string(index=False, float_format=lambda value: f"{value:.3f}", na_rep="N/A"),
    ]
    if ranked_depths.empty:
        lines.append("Answer: No usable depths were available for this comparison.")
    else:
        comparison = "; ".join(
            f"{row['Depth group']}: {row['Average magnitude']:.3f}"
            for _, row in ranked_depths.iterrows()
        )
        lines.append("Answer (highest mean first): " + comparison + ".")
    lines.extend([
        "", "Depth groups: shallow 0-70 km; intermediate >70-300 km; deep >300-700 km.",
        f"Excluded from the depth comparison only: {excluded:,} missing or out-of-range depths.",
        "Averages describe this catalog subset; they do not measure energy or predict earthquakes.",
        "Catalog entries can be revised. These results use the included CSV snapshot.",
    ])
    return "\n".join(lines) + "\n"


def save_chart(months, path):
    figure, axis = plt.subplots(figsize=(11, 6))
    bars = axis.bar(months["Month"].str[:3], months["Earthquakes"], color="#397a91")
    maximum = int(months["Earthquakes"].max())
    for bar, count in zip(bars, months["Earthquakes"]):
        if count == maximum:
            bar.set_color("#dc8545")
    axis.bar_label(bars, padding=3, fontsize=9)
    axis.set_title("2025 earthquakes by month", fontsize=17, pad=16)
    axis.set_ylabel("Number of earthquakes")
    axis.set_xlabel("Month (UTC)")
    axis.set_ylim(0, maximum * 1.18)
    axis.spines[["top", "right"]].set_visible(False)
    axis.set_axisbelow(True)
    axis.grid(axis="y", alpha=0.2)
    figure.text(0.5, 0.015, "Source: USGS catalog snapshot | Worldwide | Magnitude >= 4.5", ha="center", fontsize=9)
    figure.tight_layout(rect=[0, 0.035, 1, 1])
    figure.savefig(path, dpi=160)
    plt.close(figure)


def run_analysis(data_path, output_dir):
    data, audit = clean_catalog(load_catalog(data_path))
    months = monthly_counts(data)
    depths, excluded = depth_summary(data)
    report = make_report(months, depths, audit, excluded)
    output_dir.mkdir(parents=True, exist_ok=True)
    months.to_csv(output_dir / "monthly_counts.csv", index=False)
    depths.to_csv(output_dir / "depth_summary.csv", index=False, float_format="%.6f")
    (output_dir / "report.txt").write_text(report, encoding="utf-8")
    save_chart(months, output_dir / "monthly_earthquakes.png")
    return report


def main():
    parser = argparse.ArgumentParser(description="Analyze the included USGS earthquake catalog.")
    parser.add_argument("--data", type=Path, default=ROOT / "data" / "usgs_2025_m45.csv")
    parser.add_argument("--output", type=Path, default=ROOT / "results")
    args = parser.parse_args()
    try:
        report = run_analysis(args.data, args.output)
    except (OSError, ValueError, pd.errors.ParserError) as error:
        print(f"Could not analyze the catalog: {error}", file=sys.stderr)
        return 1
    print(report)
    print(f"Saved tables, report, and chart in: {args.output.resolve()}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
