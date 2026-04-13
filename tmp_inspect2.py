import pickle, os
import pandas as pd

base = r'c:\Users\luisb\Desktop\MIACD\AVD2026\data\f1_cache\2025\2025-03-16_Australian_Grand_Prix\2025-03-16_Race'

files = {
    '_extended_timing_data': '_extended_timing_data.ff1pkl',
    'car_data': 'car_data.ff1pkl',
    'driver_info': 'driver_info.ff1pkl',
    'lap_count': 'lap_count.ff1pkl',
    'position_data': 'position_data.ff1pkl',
    'race_control_messages': 'race_control_messages.ff1pkl',
    'session_info': 'session_info.ff1pkl',
    'session_status_data': 'session_status_data.ff1pkl',
    'timing_app_data': 'timing_app_data.ff1pkl',
    'track_status_data': 'track_status_data.ff1pkl',
    'weather_data': 'weather_data.ff1pkl',
}

def inspect_value(v, indent=2):
    pad = ' ' * indent
    if isinstance(v, pd.DataFrame):
        print(f"{pad}DataFrame shape={v.shape}, cols={list(v.columns)}")
        print(v.head(2).to_string(max_cols=8))
    elif isinstance(v, pd.Series):
        print(f"{pad}Series len={len(v)}, name={v.name}")
    elif isinstance(v, dict):
        print(f"{pad}dict keys={list(v.keys())[:8]}")
        first_k = list(v.keys())[0]
        inspect_value(v[first_k], indent+2)
    elif isinstance(v, list):
        print(f"{pad}list len={len(v)}, first={repr(v[0])[:120] if v else 'empty'}")
    elif isinstance(v, tuple):
        print(f"{pad}tuple len={len(v)}")
        for i, item in enumerate(v[:2]):
            inspect_value(item, indent+2)
    else:
        print(f"{pad}{type(v).__name__}: {repr(v)[:120]}")

for name, fname in files.items():
    path = os.path.join(base, fname)
    size_mb = os.path.getsize(path) / 1e6
    with open(path, 'rb') as fh:
        obj = pickle.load(fh)
    data = obj['data']
    print(f"\n{'='*60}")
    print(f"{name}  [{size_mb:.2f} MB]")
    print(f"  data type: {type(data).__name__}")
    inspect_value(data)
