from pathlib import Path
import pickle
import pandas as pd

# Paths
PROJECT_ROOT = Path(__file__).resolve().parent.parent
BASE = PROJECT_ROOT / "data" / "cache" / "2023" / "2023-03-05_Bahrain_Grand_Prix" / "2023-03-05_Race"

# Load data
with open(BASE / "timing_app_data.ff1pkl", "rb") as f:
    df = pickle.load(f)["data"]

# Sort for proper filling
df = df.sort_values(["Driver", "Time"])

# Fill tyre data BEFORE filtering
df["Compound"] = df.groupby("Driver")["Compound"].ffill()
df["New"] = df.groupby("Driver")["New"].ffill()

# Keep only lap rows
df = df[df["LapNumber"].notna()].copy()
df["LapNumber"] = df["LapNumber"].astype(int)

# Driver info
with open(BASE / "driver_info.ff1pkl", "rb") as f:
    driver_info = pickle.load(f)["data"]

driver_map = {k: v["FullName"] for k, v in driver_info.items()}

# Build stints
stints = df.groupby(["Driver", "Stint"]).agg(
    LapStart=("LapNumber", "min"),
    Compound=("Compound", "first"),
).reset_index()

# Force first stint lap = 1
stints.loc[stints["Stint"] == 0, "LapStart"] = 1

# Add names
stints["DriverName"] = stints["Driver"].map(driver_map)

# Final format
stints = stints[[
    "Driver",
    "DriverName",
    "Stint",
    "Compound",
    "LapStart"
]].sort_values(["Driver", "Stint"])

# Save
output = PROJECT_ROOT / "data" / "csvs" / "tyre_stints.csv"
stints.to_csv(output, index=False)

print(f"Saved to {output}")