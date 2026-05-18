import pandas as pd

from utils import (
    get_gp_folders,
    get_race_folder,
    get_output_dir,
    load_ff1_pickle,
    build_driver_map,
    build_team_map,
)

# --------------------------------------------------
# Process all races
# --------------------------------------------------

for gp_folder in get_gp_folders("2025"):

    print(f"\nProcessing {ascii(gp_folder.name)}")

    race_folder = get_race_folder(gp_folder)

    if race_folder is None:
        print("  No Race folder found")
        continue

    output_dir = get_output_dir(gp_folder, "2025")

    # --------------------------------------------------
    # Load data
    # --------------------------------------------------

    df = load_ff1_pickle(
        race_folder,
        "timing_app_data.ff1pkl"
    )

    extended_timing = load_ff1_pickle(
        race_folder,
        "_extended_timing_data.ff1pkl"
    )

    lap_count_raw = load_ff1_pickle(
        race_folder,
        "lap_count.ff1pkl"
    )

    driver_info = load_ff1_pickle(
        race_folder,
        "driver_info.ff1pkl"
    )

    driver_map = build_driver_map(driver_info)
    team_map = build_team_map(driver_info)

    # --------------------------------------------------
    # Max completed laps
    # --------------------------------------------------

    lap_df = extended_timing[0].copy()

    max_laps = (
        lap_df.groupby("Driver")["NumberOfLaps"]
        .max()
        .to_dict()
    )

    # --------------------------------------------------
    # Race total laps
    # --------------------------------------------------

    total_laps_list = lap_count_raw.get(
        "TotalLaps",
        []
    )

    total_laps_series = (
        pd.to_numeric(
            pd.Series(total_laps_list),
            errors="coerce"
        )
        .dropna()
    )

    # --------------------------------------------------
    # Cleanup timing data
    # --------------------------------------------------

    df = df.sort_values([
        "Driver",
        "Time"
    ])

    df["Stint"] = (
        df.groupby("Driver")["Stint"]
        .ffill()
    )

    df["Compound"] = (
        df.groupby("Driver")["Compound"]
        .ffill()
    )

    df["New"] = (
        df.groupby("Driver")["New"]
        .ffill()
    )

    df = df[
        df["LapNumber"].notna()
    ].copy()

    df["LapNumber"] = (
        df["LapNumber"].astype(int)
    )

    # --------------------------------------------------
    # Official race distance
    # --------------------------------------------------

    if not total_laps_series.empty:
        race_total_laps = int(
            total_laps_series.max()
        )
    else:
        race_total_laps = int(
            df["LapNumber"].max()
        )

    # --------------------------------------------------
    # Build stints
    # --------------------------------------------------

    stints = []

    for driver in sorted(
        df["Driver"].dropna().unique()
    ):

        driver_df = df[
            df["Driver"] == driver
        ].sort_values("LapNumber")

        if driver_df.empty:
            continue

        driver_max_lap = int(
            max_laps.get(
                driver,
                driver_df["LapNumber"].max()
            )
        )

        grouped = driver_df.groupby("Stint")

        driver_stints = []

        for stint, g in grouped:

            laps = sorted(
                g["LapNumber"].unique()
            )

            if not laps:
                continue

            lap_start = (
                1 if stint == 0
                else laps[0]
            )

            compound_values = (
                g["Compound"].dropna()
            )

            compound = (
                compound_values.iloc[0]
                if not compound_values.empty
                else "UNKNOWN"
            )

            driver_name = driver_map.get(driver, driver)

            driver_stints.append({
                "Driver": driver,
                "DriverName": driver_name,
                "Team": team_map.get(driver),
                "Stint": int(stint),
                "Compound": compound,
                "LapStart": int(lap_start)
            })

        # --------------------------------------------------
        # Calculate stint ends
        # --------------------------------------------------

        for i in range(len(driver_stints)):

            current = driver_stints[i]

            if i < len(driver_stints) - 1:

                next_start = (
                    driver_stints[i + 1]["LapStart"]
                )

                lap_end = next_start - 1

            else:

                lap_end = (
                    race_total_laps
                    if driver_max_lap >= race_total_laps - 2
                    else driver_max_lap
                )

            current["LapEnd"] = int(lap_end)

            current["StintLength"] = int(
                lap_end
                - current["LapStart"]
                + 1
            )

            stints.append(current)

    # --------------------------------------------------
    # Save
    # --------------------------------------------------

    stints_df = pd.DataFrame(stints)[[
        "Driver",
        "DriverName",
        "Team",
        "Stint",
        "Compound",
        "LapStart",
        "LapEnd",
        "StintLength"
    ]]

    stints_df = stints_df.sort_values([
        "Driver",
        "Stint"
    ])

    output = (
        output_dir /
        "tyre_stints.csv"
    )

    stints_df.to_csv(
        output,
        index=False
    )

    print(f"  Saved -> {ascii(output)}")