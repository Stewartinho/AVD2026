from pathlib import Path
import pickle
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parent.parent
BASE = PROJECT_ROOT / "data" / "cache" / "2023" / "2023-03-05_Bahrain_Grand_Prix" / "2023-03-05_Race"

# car data
with open(BASE / "car_data.ff1pkl", "rb") as f:
    car_data = pickle.load(f)["data"]

# lap timing
with open(BASE / "_extended_timing_data.ff1pkl", "rb") as f:
    timing = pickle.load(f)["data"][0]  # first DataFrame

laps = timing.copy()
laps = laps[laps["LapTime"].notna()].copy()

laps["LapNumber"] = laps["NumberOfLaps"]
laps = laps[["Driver", "LapNumber", "Time", "LapTime"]]

max_lap = laps["LapNumber"].max()

driver_last_lap = laps.groupby("Driver")["LapNumber"].max()

valid_drivers = driver_last_lap[driver_last_lap >= max_lap - 1].index

laps = laps.sort_values(["Driver", "LapNumber"])

laps["LapStart"] = laps.groupby("Driver")["Time"].shift(1)
laps["LapEnd"] = laps["Time"]

# First lap fallback
laps["LapStart"] = laps["LapStart"].fillna(pd.Timedelta(seconds=0))

results = []

for driver, df_car in car_data.items():
    if driver not in valid_drivers:
        continue

    df_car = df_car.sort_values("Time")

    driver_laps = laps[laps["Driver"] == driver]

    for _, lap in driver_laps.iterrows():
        mask = (df_car["Time"] >= lap["LapStart"]) & (df_car["Time"] <= lap["LapEnd"])
        lap_speeds = df_car.loc[mask, "Speed"]

        if len(lap_speeds) == 0:
            continue

        avg_speed = lap_speeds.mean()

        results.append({
            "Driver": driver,
            "LapNumber": int(lap["LapNumber"]),
            "AvgSpeed": avg_speed
        })

df_lap_speed = pd.DataFrame(results)

lap_stats = df_lap_speed.groupby("LapNumber").agg(
    AvgSpeed=("AvgSpeed", "mean"),
    StdDev=("AvgSpeed", "std")
).reset_index()

lap_stats["StdDevAbove"] = lap_stats["AvgSpeed"] + lap_stats["StdDev"]
lap_stats["StdDevBelow"] = lap_stats["AvgSpeed"] - lap_stats["StdDev"]

lap_stats = lap_stats.round(2)

output = PROJECT_ROOT / "data" / "csvs" / "lap_speed_stats.csv"
lap_stats.to_csv(output, index=False)

print(f"Saved to {output}")