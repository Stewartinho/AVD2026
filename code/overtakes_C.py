from pathlib import Path
import pickle
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parent.parent
BASE = PROJECT_ROOT / "data" / "cache" / "2023" / "2023-03-05_Bahrain_Grand_Prix" / "2023-03-05_Race"

# Load data
with open(BASE / "driver_info.ff1pkl", "rb") as f:
    driver_info = pickle.load(f)["data"]

driver_map = {
    k: v["FullName"]
    for k, v in driver_info.items()
}
with open(BASE / "_extended_timing_data.ff1pkl", "rb") as f:
    timing_tuple = pickle.load(f)["data"]

with open(BASE / "position_data.ff1pkl", "rb") as f:
    position_data = pickle.load(f)["data"]

pos_df = timing_tuple[1].copy()
pos_df = pos_df.sort_values("Time")

# Optional: reduce noise
pos_df["Time"] = pos_df["Time"].dt.round("100ms")

pivot = pos_df.pivot_table(
    index="Time",
    columns="Driver",
    values="Position",
    aggfunc="last"
)

pivot = pivot.sort_index().ffill()

results = []
times = pivot.index

for i in range(1, len(times)):
    t = times[i]
    prev_t = times[i-1]

    curr = pivot.loc[t]
    prev = pivot.loc[prev_t]

    for driver in pivot.columns:
        if pd.isna(curr[driver]) or pd.isna(prev[driver]):
            continue

        # gained position
        if curr[driver] < prev[driver]:

            candidates = [
                d for d in pivot.columns
                if prev[d] < prev[driver] and curr[d] > curr[driver]
            ]

            for other in candidates:

                if prev[driver] > prev[other] and curr[driver] < curr[other]:

                    def get_status_and_xy(d):
                        df = position_data[d]
                        idx = (df["Time"] - t).abs().idxmin()
                        row = df.loc[idx]
                        return row["Status"], row["X"], row["Y"]

                    status_a, x, y = get_status_and_xy(driver)
                    status_b, _, _ = get_status_and_xy(other)

                    if status_a != "OnTrack" or status_b != "OnTrack":
                        continue

                    results.append({
                        "Time": t,
                        "OvertakingDriver": driver,
                        "OvertakingDriverName": driver_map.get(driver, driver),
                        "OvertakenDriver": other,
                        "OvertakenDriverName": driver_map.get(other, other),
                        "X": x,
                        "Y": y,
                        "FromPosition": prev[driver],
                        "ToPosition": curr[driver]
                    })

df_overtakes = pd.DataFrame(results)
# Add driver names already included in results

# Fix position formatting
df_overtakes["FromPosition"] = df_overtakes["FromPosition"].astype(int)
df_overtakes["ToPosition"] = df_overtakes["ToPosition"].astype(int)

# Reorder columns
df_overtakes = df_overtakes[[
    "Time",
    "OvertakingDriver",
    "OvertakingDriverName",
    "OvertakenDriver",
    "OvertakenDriverName",
    "FromPosition",
    "ToPosition",
    "X",
    "Y"
]]
# Remove duplicates
df_overtakes = df_overtakes.drop_duplicates(
    subset=["OvertakingDriver", "OvertakenDriver", "FromPosition", "ToPosition"]
)

output = PROJECT_ROOT / "data" / "csvs" / "overtakes.csv"
df_overtakes.to_csv(output, index=False)

print(f"Saved to {output}")