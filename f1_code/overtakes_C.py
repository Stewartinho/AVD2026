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

    print(f"\nProcessing overtakes: {ascii(gp_folder.name)}")

    race_folder = get_race_folder(gp_folder)

    if race_folder is None:
        print("  No Race folder found")
        continue

    output_dir = get_output_dir(gp_folder)

    # =====================================================
    # LOAD DATA
    # =====================================================
    driver_info = load_ff1_pickle(
        race_folder,
        "driver_info.ff1pkl"
    )

    driver_map = build_driver_map(driver_info)
    team_map = build_team_map(driver_info)

    timing_tuple = load_ff1_pickle(
        race_folder,
        "_extended_timing_data.ff1pkl"
    )

    position_data = load_ff1_pickle(
        race_folder,
        "position_data.ff1pkl"
    )

    # =====================================================
    # POSITION DATA
    # =====================================================
    pos_df = timing_tuple[1].copy()

    pos_df = pos_df.sort_values("Time")

    pos_df["Time"] = (
        pos_df["Time"]
        .dt.round("100ms")
    )

    pivot = pos_df.pivot_table(
        index="Time",
        columns="Driver",
        values="Position",
        aggfunc="last"
    )

    pivot = pivot.sort_index().ffill()

    results = []

    times = pivot.index
    import numpy as np

    # =====================================================
    # DETECT OVERTAKES (HIGH PERFORMANCE NUMPY VECTORIZED)
    # =====================================================
    pivot_values = pivot.values
    drivers = list(pivot.columns)

    # Identify indices where any driver's position changed
    has_change = np.any(pivot_values[1:] != pivot_values[:-1], axis=1)
    change_indices = np.where(has_change)[0] + 1

    for i in change_indices:
        t = times[i]
        curr = pivot_values[i]
        prev = pivot_values[i - 1]

        for d_idx, driver in enumerate(drivers):
            curr_pos = curr[d_idx]
            prev_pos = prev[d_idx]

            if pd.isna(curr_pos) or pd.isna(prev_pos):
                continue

            # Driver gained position
            if curr_pos < prev_pos:

                for other_idx, other in enumerate(drivers):
                    if other_idx == d_idx:
                        continue

                    curr_other = curr[other_idx]
                    prev_other = prev[other_idx]

                    if pd.isna(curr_other) or pd.isna(prev_other):
                        continue

                    # Confirm swap
                    if prev_pos > prev_other and curr_pos < curr_other:

                        def get_status_and_xy(d):

                            df = position_data[d]

                            idx = (
                                df["Time"] - t
                            ).abs().idxmin()

                            row = df.loc[idx]

                            return (
                                row["Status"],
                                row["X"],
                                row["Y"]
                            )

                        status_a, x, y = get_status_and_xy(driver)

                        status_b, _, _ = get_status_and_xy(other)

                        # Ignore pit overtakes
                        if (
                            status_a != "OnTrack"
                            or status_b != "OnTrack"
                        ):
                            continue

                        overtaking_name = driver_map.get(driver, driver)
                        overtaken_name = driver_map.get(other, other)

                        results.append({
                            "Time": t,
                            "OvertakingDriver": driver,
                            "OvertakingDriverName": overtaking_name,
                            "OvertakingTeam": team_map.get(driver),

                            "OvertakenDriver": other,
                            "OvertakenDriverName": overtaken_name,
                            "OvertakenTeam": team_map.get(other),
                            "FromPosition": int(prev_pos),
                            "ToPosition": int(curr_pos),
                            "X": x,
                            "Y": y
                        })

    # =====================================================
    # FINAL DATAFRAME
    # =====================================================
    df_overtakes = pd.DataFrame(results)

    if not df_overtakes.empty:

        df_overtakes = df_overtakes.drop_duplicates(
            subset=[
                "OvertakingDriver",
                "OvertakenDriver",
                "FromPosition",
                "ToPosition"
            ]
        )

        df_overtakes = df_overtakes[[
            "Time",
            "OvertakingDriver",
            "OvertakingDriverName",
            "OvertakingTeam",
            "OvertakenDriver",
            "OvertakenDriverName",
            "OvertakenTeam",
            "FromPosition",
            "ToPosition",
            "X",
            "Y"
        ]]

    # =====================================================
    # SAVE CSV
    # =====================================================
    output = output_dir / "overtakes.csv"

    df_overtakes.to_csv(
        output,
        index=False
    )

    print(f"Saved to {ascii(output)}")