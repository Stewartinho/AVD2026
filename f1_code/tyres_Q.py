import pickle
import pandas as pd
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
BASE = PROJECT_ROOT / "data" / "cache" / "2023" / "2023-03-05_Bahrain_Grand_Prix" / "2023-03-05_Race"

# 1️⃣ Load extended timing data & build max lap dict per driver
with open(BASE / "_extended_timing_data.ff1pkl", "rb") as f:
    ext_data = pickle.load(f)

# FastF1 caches are typically wrapped in a dict. Extract safely.
if isinstance(ext_data, dict):
    ext_data = ext_data.get("data") or next(iter(ext_data.values()))

# Extract the lap-by-lap DataFrame (first element if tuple/list)
if isinstance(ext_data, (list, tuple)):
    ext_df = ext_data[0]
elif isinstance(ext_data, pd.DataFrame):
    ext_df = ext_data
else:
    raise TypeError(f"Unexpected data structure: {type(ext_data)}")

# Extract highest lap number per driver
driver_max_laps = {
    str(k): int(v) 
    for k, v in ext_df.groupby("Driver")["NumberOfLaps"].max().to_dict().items()
}
print(f"📊 Extracted official max laps for {len(driver_max_laps)} drivers")

# 2️⃣ Load timing app data (tyre/compound info)
with open(BASE / "timing_app_data.ff1pkl", "rb") as f:
    app_df = pickle.load(f)["data"]

# Keep only actual lap rows
app_df = app_df[app_df["LapNumber"].notna()].copy()
app_df["LapNumber"] = app_df["LapNumber"].astype(int)
app_df = app_df.sort_values(["Driver", "LapNumber"]).reset_index(drop=True)

# Forward-fill compound per driver (assigns pit stop compound to subsequent laps)
app_df["Compound"] = app_df.groupby("Driver")["Compound"].ffill()
app_df = app_df.dropna(subset=["Compound"])
print(f"✅ Processed {app_df.shape[0]} valid lap rows with tyre data")

# 3️⃣ Load driver info
with open(BASE / "driver_info.ff1pkl", "rb") as f:
    driver_info = pickle.load(f)["data"]
driver_map = {str(k): v["FullName"] for k, v in driver_info.items()}

# 4️⃣ Build stints by detecting compound changes
stints = []
for driver in app_df["Driver"].unique():
    drv_laps = app_df[app_df["Driver"] == driver].sort_values("LapNumber").reset_index(drop=True)
    if drv_laps.empty:
        continue

    # Get official max lap from extended timing data
    max_lap_official = driver_max_laps.get(str(driver), drv_laps["LapNumber"].max())

    laps = drv_laps["LapNumber"].values
    compounds = drv_laps["Compound"].values

    # Find indices where compound changes
    change_idx = [0]
    for i in range(1, len(compounds)):
        if compounds[i] != compounds[i-1]:
            change_idx.append(i)

    # Build stint records
    for idx, start_pos in enumerate(change_idx):
        compound = compounds[start_pos]
        lap_start = int(laps[start_pos])

        if idx < len(change_idx) - 1:
            # Intermediate stints end right before the next compound change
            lap_end = int(laps[change_idx[idx+1]] - 1)
        else:
            # 🔑 Final stint: use the official max lap from extended timing data
            lap_end = max_lap_official

        # Safety check: prevent negative stint length
        if lap_end < lap_start:
            lap_end = lap_start

        stints.append({
            "Driver": driver,
            "DriverName": driver_map.get(str(driver), driver),
            "Stint": idx,
            "Compound": compound,
            "LapStart": lap_start,
            "LapEnd": lap_end,
            "StintLength": lap_end - lap_start + 1
        })

# 5️⃣ Finalize & save
if not stints:
    raise ValueError("❌ No stints extracted. Check the debug prints above.")

stints_df = pd.DataFrame(stints)
cols = ["Driver", "DriverName", "Stint", "Compound", "LapStart", "LapEnd", "StintLength"]
stints_df = stints_df[cols].sort_values(["Driver", "Stint"])

output = PROJECT_ROOT / "data" / "csvs" / "tyre_stints.csv"
stints_df.to_csv(output, index=False)
print(f"🏁 Successfully saved {len(stints_df)} stints to {output}")