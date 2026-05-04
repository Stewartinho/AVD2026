import pickle, os, sys
import pandas as pd
from pathlib import Path


BASE_DIR = Path(__file__).resolve().parent  # directory of this script

base = BASE_DIR/'data' / "cache"/ "2023" / "2023-03-05_Bahrain_Grand_Prix" / "2023-03-05_Race"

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

out = open(BASE_DIR/ 'tmp_schema1.txt', 'w', encoding='utf-8')

def pr(*args):
    print(*args)
    print(*args, file=out)

def inspect_data(name, data, size_mb):
    pr(f"\n{'='*65}")
    pr(f"FILE: {name}  [{size_mb:.2f} MB]")
    pr(f"  data type: {type(data).__name__}")

    if isinstance(data, pd.DataFrame):
        pr(f"  shape: {data.shape}")
        pr(f"  columns: {list(data.columns)}")
        pr(f"  dtypes:\n{data.dtypes.to_string()}")
        pr(f"  sample (2 rows):\n{data.head(2).to_string()}")

    elif isinstance(data, tuple):
        pr(f"  tuple length: {len(data)}")
        for i, item in enumerate(data):
            pr(f"  --- tuple[{i}] type: {type(item).__name__} ---")
            if isinstance(item, pd.DataFrame):
                pr(f"    shape: {item.shape}")
                pr(f"    columns: {list(item.columns)}")
                pr(f"    sample:\n{item.head(2).to_string()}")
            elif isinstance(item, list):
                pr(f"    list len={len(item)}, first={repr(item[0])[:100] if item else 'empty'}")
            else:
                pr(f"    {repr(item)[:200]}")

    elif isinstance(data, dict):
        keys = list(data.keys())
        pr(f"  keys (first 10): {keys[:10]}")
        first_v = data[keys[0]]
        pr(f"  first value type: {type(first_v).__name__}")
        if isinstance(first_v, pd.DataFrame):
            pr(f"    shape: {first_v.shape}")
            pr(f"    columns: {list(first_v.columns)}")
            pr(f"    dtypes:\n{first_v.dtypes.to_string()}")
            pr(f"    sample:\n{first_v.head(2).to_string()}")
        elif isinstance(first_v, dict):
            pr(f"    sub-keys: {list(first_v.keys())[:10]}")
            for k2, v2 in list(first_v.items())[:5]:
                pr(f"      {k2}: {repr(v2)[:100]}")
        elif isinstance(first_v, list):
            pr(f"    list len={len(first_v)}, first={repr(first_v[0])[:100] if first_v else 'empty'}")
        else:
            pr(f"    {repr(first_v)[:200]}")
    else:
        pr(f"  {repr(data)[:400]}")

for name, fname in files.items():
    path = os.path.join(base, fname)
    size_mb = os.path.getsize(path) / 1e6
    with open(path, 'rb') as fh:
        obj = pickle.load(fh)
    data = obj['data']
    inspect_data(name, data, size_mb)

out.close()
pr("\nDone! Written to tmp_schema1.txt")
