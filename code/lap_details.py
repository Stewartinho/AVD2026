from pathlib import Path
import pickle
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parent.parent

BASE = (
    PROJECT_ROOT /
    "data" /
    "cache" /
    "2023" /
    "2023-03-05_Bahrain_Grand_Prix" /
    "2023-03-05_Race"
)

with open(BASE / "_extended_timing_data.ff1pkl", "rb") as f:
    extended_timing = pickle.load(f)["data"]

lap_df = extended_timing[0].copy()


with open(BASE / "driver_info.ff1pkl", "rb") as f:
    driver_info = pickle.load(f)["data"]

driver_map = {
    str(k): v["FullName"]
    for k, v in driver_info.items()
}

lap_df = lap_df[
    lap_df["LapTime"].notna()
].copy()

lap_df["Driver"] = (
    lap_df["Driver"].astype(str)
)

lap_df["DriverName"] = (
    lap_df["Driver"].map(driver_map)
)

lap_df["LapNumber"] = (
    lap_df["NumberOfLaps"].astype(int)
)

lap_df["LapSeconds"] = (
    lap_df["LapTime"]
    .dt.total_seconds()
    .round(3)
)

# Inverse for visualization sizing
lap_df["LapSpeedMetric"] = (
    1 / lap_df["LapSeconds"]
)

lap_df["IsFastestLap"] = False
best_so_far = float("inf")
lap_df = lap_df.sort_values("Time")

for idx in lap_df.index:

    lap_time = lap_df.loc[idx, "LapSeconds"]

    if lap_time < best_so_far:
        best_so_far = lap_time
        lap_df.loc[idx, "IsFastestLap"] = True

lap_df["Position"] = (
    lap_df.groupby("LapNumber")["LapSeconds"]
    .rank(method="first")
    .astype(int)
)

lap_details = lap_df[[
    "LapNumber",
    "Driver",
    "DriverName",
    "Position",
    "LapSeconds",
    "LapSpeedMetric",
    "IsPersonalBest",
    "IsFastestLap"
]].sort_values([
    "LapNumber",
    "Position"
])

output = (
    PROJECT_ROOT /
    "data" /
    "csvs" /
    "lap_details.csv"
)

lap_details.to_csv(output, index=False)
print(f"Saved to {output}")