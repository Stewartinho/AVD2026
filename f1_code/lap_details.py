import pandas as pd

from utils import (
    get_gp_folders,
    get_race_folder,
    get_output_dir,
    load_ff1_pickle,
    build_driver_map,
    build_team_map,
)

# =========================================================
# LOOP THROUGH ALL RACES
# =========================================================
for gp_folder in get_gp_folders():

    print(f"\nProcessing lap details: {ascii(gp_folder.name)}")

    race_folder = get_race_folder(gp_folder)

    if race_folder is None:
        print("  No Race folder found")
        continue

    output_dir = get_output_dir(gp_folder)

    # =====================================================
    # LOAD DATA
    # =====================================================
    extended_timing = load_ff1_pickle(
        race_folder,
        "_extended_timing_data.ff1pkl"
    )

    lap_df = extended_timing[0].copy()

    driver_info = load_ff1_pickle(
        race_folder,
        "driver_info.ff1pkl"
    )

    driver_map = build_driver_map(driver_info)
    team_map = build_team_map(driver_info)

    # =====================================================
    # CLEAN DATA
    # =====================================================
    lap_df = lap_df[
        lap_df["LapTime"].notna()
    ].copy()

    lap_df["Driver"] = (
        lap_df["Driver"].astype(str)
    )

    lap_df["DriverName"] = (
        lap_df["Driver"].map(driver_map)
    )

    lap_df["Team"] = (
        lap_df["Driver"].map(team_map)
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

    # =====================================================
    # FASTEST LAP TRACKING
    # =====================================================
    lap_df["IsFastestLap"] = False

    best_so_far = float("inf")

    lap_df = lap_df.sort_values("Time")

    for idx in lap_df.index:

        lap_time = lap_df.loc[idx, "LapSeconds"]

        if lap_time < best_so_far:

            best_so_far = lap_time

            lap_df.loc[idx, "IsFastestLap"] = True

    # =====================================================
    # POSITION PER LAP
    # =====================================================
    lap_df["Position"] = (
        lap_df.groupby("LapNumber")["LapSeconds"]
        .rank(method="first")
        .astype(int)
    )

    # =====================================================
    # FINAL DATAFRAME
    # =====================================================
    lap_details = lap_df[[
        "LapNumber",
        "Time",
        "Driver",
        "DriverName",
        "Team",
        "Position",
        "LapSeconds",
        "LapSpeedMetric",
        "IsPersonalBest",
        "IsFastestLap"
    ]].sort_values([
        "LapNumber",
        "Position"
    ])

    # =====================================================
    # SAVE CSV
    # =====================================================
    output = output_dir / "lap_details.csv"

    lap_details.to_csv(
        output,
        index=False
    )

    print(f"Saved to {ascii(output)}")