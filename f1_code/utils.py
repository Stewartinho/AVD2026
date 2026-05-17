from pathlib import Path
import pickle
import re

PROJECT_ROOT = Path(__file__).resolve().parent.parent

CACHE_ROOT = (
    PROJECT_ROOT /
    "data" /
    "f1_cache"
)

CSV_ROOT = (
    PROJECT_ROOT /
    "data" /
    "csvs"
)

def get_gp_folders(year="2025"):

    season_path = CACHE_ROOT / year

    return sorted([
        p for p in season_path.iterdir()
        if p.is_dir()
    ])

def get_race_folder(gp_folder):

    race_folders = [
        p for p in gp_folder.iterdir()
        if p.is_dir() and "Race" in p.name
    ]

    if not race_folders:
        return None

    return race_folders[0]

def get_output_dir(gp_folder, year="2025"):

    output_dir = (
        CSV_ROOT /
        year /
        gp_folder.name
    )

    output_dir.mkdir(
        parents=True,
        exist_ok=True
    )

    return output_dir

def load_ff1_pickle(folder, filename):

    with open(folder / filename, "rb") as f:
        return pickle.load(f)["data"]

def build_driver_map(driver_info):

    return {
        str(k): v["FullName"]
        for k, v in driver_info.items()
    }

def build_team_map(driver_info):

    return {
        str(k): v["TeamName"]
        for k, v in driver_info.items()
    }

def build_team_color_map(driver_info):

    team_colors = {}

    for v in driver_info.values():

        team_name = v.get("TeamName")
        team_colour = v.get("TeamColour")

        if not team_name or not team_colour:
            continue

        # FastF1 gives colours without "#"
        team_colors[team_name] = f"#{team_colour}"

    return team_colors

def build_driver_color_map(driver_info):

    driver_colors = {}

    for v in driver_info.values():

        full_name = v.get("FullName")
        team_colour = v.get("TeamColour")

        if not full_name or not team_colour:
            continue

        driver_colors[full_name] = f"#{team_colour}"

    return driver_colors

def format_gp_name(folder_name):

    # Remove leading numbers/date
    cleaned = re.sub(r"^[^A-Za-z]+", "", folder_name)

    # Replace underscores
    cleaned = cleaned.replace("_", " ")

    return cleaned