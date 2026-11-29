# Overview

Earthquake Explorer uses Python and Pandas to study worldwide earthquakes recorded by the USGS during 2025. The included CSV contains 8,559 earthquakes with a magnitude of 4.5 or higher. The important fields are the event time, magnitude, and depth in kilometers. Data comes from the [USGS Earthquake Catalog](https://earthquake.usgs.gov/fdsnws/event/1/); the exact query, download time, record count, and file checksum are saved in [data/source.json](data/source.json).

My purpose is to learn how to clean a real dataset and use filtering, grouping, counts, and averages to answer specific questions. The program prints a report, saves two CSV summaries, and draws a chart of the monthly earthquake totals.

[Software Demo Video](https://youtu.be/SNEWb2HvuZo)

# Data Analysis Results

**1. Which months had the most earthquakes with a magnitude of 4.5 or higher during 2025?**

July had the most, with **1,321 earthquakes**. August was next with 983, followed by September with 802. Dates are grouped by UTC month.

| Month | Earthquakes |
| --- | ---: |
| January | 655 |
| February | 571 |
| March | 539 |
| April | 600 |
| May | 595 |
| June | 553 |
| July | 1,321 |
| August | 983 |
| September | 802 |
| October | 756 |
| November | 622 |
| December | 562 |

![Earthquake counts by month](results/monthly_earthquakes.png)

**2. How does average magnitude compare between shallow, intermediate, and deep earthquakes in that same dataset?**

| Depth group | Depth in kilometers | Earthquakes | Average magnitude |
| --- | --- | ---: | ---: |
| Shallow | 0 through 70 | 6,946 | 4.821 |
| Intermediate | Greater than 70 through 300 | 1,327 | 4.762 |
| Deep | Greater than 300 through 700 | 286 | 4.763 |

Shallow earthquakes had the highest average magnitude in this snapshot. The other two means were very close. These are arithmetic means of reported magnitudes for this selected catalog, not comparisons of released energy or predictions of future earthquakes.

The program converts dates and numbers, filters to the selected year and magnitude range, and removes repeated event IDs. Missing or invalid depths are excluded only from the second question, so those events can still count toward monthly totals. This snapshot required no exclusions. Counts sum to 8,559 for both questions. Catalog entries can be revised, so a future download may produce different results. The included file keeps this analysis reproducible.

# Development Environment

The program was developed on macOS in Visual Studio Code using Python 3.14.6, Pandas 3.1.1, and Matplotlib 3.11.2. Pandas handles the data analysis, and Matplotlib saves the chart. The standard library handles paths, command-line arguments, and downloading the optional replacement CSV.

From the project folder, run:

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python earthquake_explorer.py
```

The included data makes the analysis work offline after installing dependencies. The output files are saved in `results/`: `report.txt`, `monthly_counts.csv`, `depth_summary.csv`, and `monthly_earthquakes.png`. Opening the PNG displays the chart; the command itself does not launch a window.

To analyze another CSV with the same columns or write to another folder:

```sh
python earthquake_explorer.py --data path/to/catalog.csv --output path/to/results
```

The program keeps the same 2025 and magnitude 4.5 filters. `time`, `mag`, and `depth` are required columns. If present, `type` is filtered to earthquakes and repeated nonmissing `id` values are removed. A missing file, missing column, or empty selection produces an error message and a nonzero exit code.

To download the current USGS version of this dataset, run `python download_data.py`, then rerun the analysis. This replaces the included CSV and source metadata; keep the original files if you need to compare snapshots.

To run the checks:

```sh
python -m unittest -v
```

The checks cover date and magnitude filtering, duplicate events, empty months, exact depth boundaries, missing depths, an empty selection, and writing the output files.

# Useful Websites

- [USGS Earthquake Catalog API](https://earthquake.usgs.gov/fdsnws/event/1/)
- [USGS explanation of earthquake depths](https://www.usgs.gov/programs/earthquake-hazards/determining-depth-earthquake)
- [Pandas getting started](https://pandas.pydata.org/docs/getting_started/index.html)
- [Pandas grouping guide](https://pandas.pydata.org/docs/user_guide/groupby.html)
- [Pandas cut reference](https://pandas.pydata.org/docs/reference/api/pandas.cut.html)
- [Matplotlib bar charts](https://matplotlib.org/stable/api/_as_gen/matplotlib.pyplot.bar.html)

# Future Work

- Let the user choose a year and minimum magnitude.
- Compare the monthly results across several years.
- Add a map showing the earthquake locations.
