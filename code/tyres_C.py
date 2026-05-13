import pickle
import pandas as pd
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
BASE = PROJECT_ROOT / "data" / "cache" / "2023" / "2023-03-05_Bahrain_Grand_Prix" / "2023-03-05_Race"

with open(BASE / "_extended_timing_data.ff1pkl", "rb") as f:
    extended_timing = pickle.load(f)["data"]

lap_df = extended_timing[0].copy()

max_laps = (
    lap_df.groupby("Driver")["NumberOfLaps"]
    .max()
    .to_dict()
)

# 1️⃣ Load timing data FIRST (so df exists for fallbacks)
with open(BASE / "timing_app_data.ff1pkl", "rb") as f:
    df = pickle.load(f)["data"]

df = df.sort_values(["Driver", "Time"])

# Forward-fill missing stint/compound/new data BEFORE filtering
df["Stint"] = df.groupby("Driver")["Stint"].ffill()
df["Compound"] = df.groupby("Driver")["Compound"].ffill()
df["New"] = df.groupby("Driver")["New"].ffill()

# Keep only lap rows
df = df[df["LapNumber"].notna()].copy()
df["LapNumber"] = df["LapNumber"].astype(int)

# 2️⃣ Safely extract official race distance
with open(BASE / "lap_count.ff1pkl", "rb") as f:
    lap_count_raw = pickle.load(f)["data"]

total_laps_list = lap_count_raw.get("TotalLaps", [])

# Wrap in pd.Series first so .dropna() works, then safely convert
total_laps_series = pd.to_numeric(pd.Series(total_laps_list), errors='coerce').dropna()

# Fallback to actual data max if lap_count is empty/corrupted
RACE_TOTAL_LAPS = int(total_laps_series.max()) if not total_laps_series.empty else int(df["LapNumber"].max())

# 3️⃣ Load driver info
with open(BASE / "driver_info.ff1pkl", "rb") as f:
    driver_info = pickle.load(f)["data"]
driver_map = {k: v["FullName"] for k, v in driver_info.items()}

# 4️⃣ Build stints
stints = []
for driver in sorted(df["Driver"].dropna().unique()):
    driver_df = df[df["Driver"] == driver].sort_values("LapNumber").copy()
    if driver_df.empty:
        continue

    driver_max_lap = int(
        max_laps.get(driver, driver_df["LapNumber"].max())
    )
    grouped = driver_df.groupby("Stint")
    driver_stints = []

    for stint, g in grouped:
        laps = sorted(g["LapNumber"].unique())
        if not laps:
            continue

        lap_start = 1 if stint == 0 else laps[0]
        compound_values = g["Compound"].dropna()
        compound = compound_values.iloc[0] if not compound_values.empty else "UNKNOWN"

        driver_stints.append({
            "Driver": driver,
            "DriverName": driver_map.get(driver, driver),
            "Stint": int(stint),
            "Compound": compound,
            "LapStart": int(lap_start)
        })

    for i in range(len(driver_stints)):
        current = driver_stints[i]
        if i < len(driver_stints) - 1:
            next_start = driver_stints[i + 1]["LapStart"]
            lap_end = next_start - 1
        else:
            # ✅ Fixed variable name: driver_max_lap (was driver_last_lap)
            lap_end = RACE_TOTAL_LAPS if driver_max_lap >= RACE_TOTAL_LAPS - 2 else driver_max_lap

        current["LapEnd"] = int(lap_end)
        current["StintLength"] = int(lap_end - current["LapStart"] + 1)
        stints.append(current)

# 5️⃣ Finalize & save
stints_df = pd.DataFrame(stints)[["Driver", "DriverName", "Stint", "Compound", "LapStart", "LapEnd", "StintLength"]]
stints_df = stints_df.sort_values(["Driver", "Stint"])

output = PROJECT_ROOT / "data" / "csvs" / "tyre_stints.csv"
stints_df.to_csv(output, index=False)
print(f"✅ Saved to {output}")