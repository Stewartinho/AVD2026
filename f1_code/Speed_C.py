import pandas as pd

from utils import (
    get_gp_folders,
    get_race_folder,
    get_output_dir,
    load_ff1_pickle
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

    car_data = load_ff1_pickle(
        race_folder,
        "car_data.ff1pkl"
    )

    timing = load_ff1_pickle(
        race_folder,
        "_extended_timing_data.ff1pkl"
    )[0]

    # --------------------------------------------------
    # Lap timing
    # --------------------------------------------------

    laps = timing.copy()

    laps = laps[
        laps["LapTime"].notna()
    ].copy()

    laps["LapNumber"] = (
        laps["NumberOfLaps"]
    )

    laps = laps[[
        "Driver",
        "LapNumber",
        "Time",
        "LapTime"
    ]]

    # --------------------------------------------------
    # Exclude retirees
    # --------------------------------------------------

    max_lap = laps["LapNumber"].max()

    driver_last_lap = (
        laps.groupby("Driver")["LapNumber"]
        .max()
    )

    valid_drivers = (
        driver_last_lap[
            driver_last_lap >= max_lap - 1
        ].index
    )

    # --------------------------------------------------
    # Lap windows
    # --------------------------------------------------

    laps = laps.sort_values([
        "Driver",
        "LapNumber"
    ])

    laps["LapStart"] = (
        laps.groupby("Driver")["Time"]
        .shift(1)
    )

    laps["LapEnd"] = laps["Time"]

    laps["LapStart"] = (
        laps["LapStart"]
        .fillna(pd.Timedelta(seconds=0))
    )

    # --------------------------------------------------
    # Calculate lap averages
    # --------------------------------------------------

    results = []

    for driver, df_car in car_data.items():

        if driver not in valid_drivers:
            continue

        df_car = df_car.sort_values("Time")

        driver_laps = laps[
            laps["Driver"] == driver
        ]

        for _, lap in driver_laps.iterrows():

            mask = (
                (df_car["Time"] >= lap["LapStart"])
                &
                (df_car["Time"] <= lap["LapEnd"])
            )

            lap_speeds = df_car.loc[
                mask,
                "Speed"
            ]

            if len(lap_speeds) == 0:
                continue

            avg_speed = lap_speeds.mean()

            results.append({
                "Driver": driver,
                "LapNumber": int(lap["LapNumber"]),
                "AvgSpeed": avg_speed
            })

    # --------------------------------------------------
    # Build lap stats
    # --------------------------------------------------

    df_lap_speed = pd.DataFrame(results)

    lap_stats = (
        df_lap_speed.groupby("LapNumber")
        .agg(
            AvgSpeed=("AvgSpeed", "mean"),
            StdDev=("AvgSpeed", "std")
        )
        .reset_index()
    )

    lap_stats["StdDevAbove"] = (
        lap_stats["AvgSpeed"]
        + lap_stats["StdDev"]
    )

    lap_stats["StdDevBelow"] = (
        lap_stats["AvgSpeed"]
        - lap_stats["StdDev"]
    )

    lap_stats = lap_stats.round(2)

    # --------------------------------------------------
    # Save
    # --------------------------------------------------

    output = (
        output_dir /
        "lap_speed_stats.csv"
    )

    lap_stats.to_csv(
        output,
        index=False
    )

    print(f"  Saved -> {ascii(output)}")