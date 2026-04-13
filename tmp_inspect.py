import pickle, sys, os

base = r'c:\Users\luisb\Desktop\MIACD\AVD2026\data\f1_cache\2025\2025-03-16_Australian_Grand_Prix\2025-03-16_Race'
files = [
    '_extended_timing_data.ff1pkl',
    'car_data.ff1pkl',
    'driver_info.ff1pkl',
    'lap_count.ff1pkl',
    'position_data.ff1pkl',
    'race_control_messages.ff1pkl',
    'session_info.ff1pkl',
    'session_status_data.ff1pkl',
    'timing_app_data.ff1pkl',
    'track_status_data.ff1pkl',
    'weather_data.ff1pkl'
]

for f in files:
    path = os.path.join(base, f)
    with open(path, 'rb') as fh:
        obj = pickle.load(fh)
    t = type(obj).__name__
    print(f'\n=== {f} ===')
    print(f'Type: {t}')
    if hasattr(obj, 'shape'):
        print(f'Shape: {obj.shape}')
        if hasattr(obj, 'columns'):
            print(f'Columns: {list(obj.columns)}')
        print(obj.head(3).to_string())
    elif isinstance(obj, dict):
        print(f'Keys: {list(obj.keys())[:10]}')
        for k, v in list(obj.items())[:3]:
            print(f'  {k}: {repr(v)[:80]}')
    elif isinstance(obj, list):
        print(f'Length: {len(obj)}')
        if obj:
            print(f'First item: {repr(obj[0])[:200]}')
    else:
        print(repr(obj)[:300])
