import pickle
import pandas as pd
from pathlib import Path

BASE_PATH = Path(r"data\f1_cache\2025")

def get_available_races():
    if not BASE_PATH.exists():
        return []
    return [d.name for d in BASE_PATH.iterdir() if d.is_dir()]

def load_race_data(race_name):
    race_path = BASE_PATH / race_name / f"{race_name.split('_')[0]}_Race"
    if not race_path.exists():
        # Try finding the _Race folder if the name is different
        race_dirs = list((BASE_PATH / race_name).glob("*_Race"))
        if race_dirs:
            race_path = race_dirs[0]
        else:
            return None, None, None

    car_file = race_path / "car_data.ff1pkl"
    pos_file = race_path / "position_data.ff1pkl"
    lap_file = race_path / "_extended_timing_data.ff1pkl"

    if not all(f.exists() for f in [car_file, pos_file, lap_file]):
        return None, None, None

    with open(car_file, 'rb') as f: car_raw = pickle.load(f)
    with open(pos_file, 'rb') as f: pos_raw = pickle.load(f)
    with open(lap_file, 'rb') as f: lap_raw = pickle.load(f)

    return car_raw['data'], pos_raw['data'], lap_raw['data'][0]

def get_telemetry_for_driver(car_data, pos_data, laps, driver_num):
    driver_laps = laps[(laps['Driver'] == driver_num) & (laps['LapTime'].notnull())].copy()
    if driver_laps.empty: return None
    
    fastest_lap = driver_laps.sort_values(by='LapTime').iloc[0]
    telemetry = car_data[driver_num].copy()
    position = pos_data[driver_num].copy()

    lap_end_time = fastest_lap['Time']
    lap_start_time = lap_end_time - fastest_lap['LapTime']

    telemetry = telemetry[(telemetry['Time'] >= lap_start_time) & (telemetry['Time'] <= lap_end_time)]
    position = position[(position['Time'] >= lap_start_time) & (position['Time'] <= lap_end_time)]
    
    telemetry = telemetry.sort_values('Time')
    position = position.sort_values('Time')
    
    merged = pd.merge_asof(telemetry, position, on='Time', direction='nearest')
    
    # --- Fix for JSON Serialization ---
    # Convert Time (timedelta) to total seconds and Date (timestamp) to string
    merged['Time'] = merged['Time'].dt.total_seconds()
    if 'Date' in merged.columns:
        merged['Date'] = merged['Date'].dt.strftime('%Y-%m-%d %H:%M:%S.%f')
    
    merged['TimeDelta'] = merged['Time'].diff().fillna(0)
    merged['Distance'] = (merged['Speed'] / 3.6 * merged['TimeDelta']).cumsum()
    
    return merged, fastest_lap

_comparison_data_cache = None

def load_comparison_data():
    global _comparison_data_cache
    if _comparison_data_cache is not None:
        return _comparison_data_cache
        
    csv_path = Path(__file__).resolve().parent / "data" / "f1_race_finishes_2023_2025(1).csv"
    if csv_path.exists():
        df_csv = pd.read_csv(csv_path)
        df_csv = df_csv[df_csv['year'] == 2025]
    else:
        df_csv = pd.DataFrame()
        
    cache_dir = Path(__file__).resolve().parent / "data" / "f1_cache" / "2025"
    rows = []
    
    if cache_dir.exists():
        for gp_folder in sorted(cache_dir.iterdir()):
            if not gp_folder.is_dir():
                continue
            parts = gp_folder.name.split("_", 1)
            if len(parts) < 2:
                continue
            gp_name = parts[1].replace("_", " ")
            
            race_subdirs = list(gp_folder.glob("*_Race"))
            if not race_subdirs:
                continue
            race_dir = race_subdirs[0]
            
            driver_file = race_dir / "driver_info.ff1pkl"
            if not driver_file.exists():
                continue
                
            with open(driver_file, 'rb') as f:
                driver_info = pickle.load(f)["data"]
                
            for driver_num, info in driver_info.items():
                tla = info.get("Tla", driver_num)
                grid = info.get("Line") # starting position
                
                rows.append({
                    "GP": gp_name,
                    "GP_folder": gp_folder.name,
                    "DriverNumber": str(driver_num),
                    "Driver": info.get("FullName", f"Driver {driver_num}"),
                    "Tla": tla,
                    "Team": info.get("TeamName", "Unknown"),
                    "TeamColor": f"#{info.get('TeamColour', 'CCCCCC')}",
                    "Grid": grid
                })
                
    df_grid = pd.DataFrame(rows)
    
    if not df_grid.empty and not df_csv.empty:
        # Merge starting positions with finishes from CSV
        merged = pd.merge(
            df_grid, 
            df_csv, 
            left_on=['GP', 'Tla'], 
            right_on=['race_name', 'driver_acronym'],
            how='left'
        )
        # Rename 'position' column to 'Finish'
        merged['Finish'] = merged['position']
        
        # Clean columns to keep only what we need
        final_cols = ['GP', 'GP_folder', 'DriverNumber', 'Driver', 'Tla', 'Team', 'TeamColor', 
                      'Grid', 'Finish', 'dnf', 'dns', 'dsq']
        df_result = merged[[c for c in final_cols if c in merged.columns]].copy()
    else:
        df_result = df_grid
        if not df_result.empty:
            df_result['Finish'] = None
            df_result['dnf'] = False
            df_result['dns'] = False
            df_result['dsq'] = False
        else:
            df_result = pd.DataFrame(columns=['GP', 'GP_folder', 'DriverNumber', 'Driver', 'Tla', 'Team', 'TeamColor', 'Grid', 'Finish', 'dnf', 'dns', 'dsq'])
        
    _comparison_data_cache = df_result
    return df_result

