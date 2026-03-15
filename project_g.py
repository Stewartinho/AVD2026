import requests
import pandas as pd
import time
import os

base_url = "https://api.openf1.org/v1"
years = [2023, 2024, 2025]
all_rows = []

print("Starting data collection for 2023–2025 races (with error handling)...")

for year in years:
    print(f"→ Processing {year}")
    
    # 1. Meetings (for nice race names)
    meetings_resp = requests.get(f"{base_url}/meetings?year={year}")
    meetings = meetings_resp.json() if meetings_resp.status_code == 200 else []
    meeting_map = {m["meeting_key"]: m.get("meeting_name", "Unknown GP") 
                   for m in meetings if isinstance(m, dict)}
    
    # 2. Sessions → only main Race sessions
    sessions_resp = requests.get(f"{base_url}/sessions?year={year}")
    sessions = sessions_resp.json() if sessions_resp.status_code == 200 else []
    race_sessions = [s for s in sessions 
                     if isinstance(s, dict) and 
                     (s.get("session_type") == "Race" or s.get("session_name") == "Race")]
    
    for session in race_sessions:
        session_key = session["session_key"]
        meeting_key = session["meeting_key"]
        
        race_name = meeting_map.get(meeting_key, session.get("location", "Unknown"))
        date_str = session.get("date_start", "")[:10]
        circuit = session.get("circuit_short_name", "Unknown")
        country = session.get("country_name", "Unknown")
        
        print(f"   Fetching race: {race_name} ({date_str}) | session_key={session_key}", end=" → ")
        
        # 3. Drivers (with safety check)
        drivers_resp = requests.get(f"{base_url}/drivers?session_key={session_key}")
        drivers = drivers_resp.json() if drivers_resp.status_code == 200 else []
        
        driver_map = {}
        if isinstance(drivers, list):
            for d in drivers:
                if isinstance(d, dict):
                    dn = d.get("driver_number")
                    if dn is not None:
                        driver_map[dn] = {
                            "full_name": d.get("full_name"),
                            "acronym": d.get("name_acronym"),
                            "team": d.get("team_name")
                        }
        else:
            print("⚠️  Drivers returned non-list → skipping this race")
            continue
        
        # 4. Race results
        results_resp = requests.get(f"{base_url}/session_result?session_key={session_key}")
        results = results_resp.json() if results_resp.status_code == 200 else []
        
        if not isinstance(results, list):
            print("⚠️  Results returned non-list → skipping")
            continue
        
        added = 0
        for r in results:
            if not isinstance(r, dict):
                continue
            dn = r.get("driver_number")
            drv = driver_map.get(dn, {"full_name": "Unknown", "acronym": "UNK", "team": "Unknown"})
            
            row = {
                "year": year,
                "race_name": race_name,
                "date": date_str,
                "circuit": circuit,
                "country": country,
                "position": r.get("position"),
                "driver_number": dn,
                "driver_name": drv["full_name"],
                "driver_acronym": drv["acronym"],
                "team": drv["team"],
                "laps_completed": r.get("number_of_laps"),
                "gap_to_leader": r.get("gap_to_leader"),
                "total_duration_seconds": r.get("duration"),
                "dnf": r.get("dnf", False),
                "dns": r.get("dns", False),
                "dsq": r.get("dsq", False),
                "meeting_key": meeting_key,
                "session_key": session_key,
            }
            all_rows.append(row)
            added += 1
        
        print(f"added {added} finishers")
        time.sleep(0.2)  # be nice to the API

# Save
df = pd.DataFrame(all_rows)
df = df.sort_values(["year", "date", "position"]).reset_index(drop=True)

script_dir = os.path.dirname(os.path.abspath(__file__))
filename = os.path.join(script_dir, "f1_race_finishes_2023_2025.csv")

filename = "f1_race_finishes_2023_2025.csv"
df.to_csv(filename, index=False)

print(f"\n✅ Done! Saved {len(df):,} race finishes to:")
print(filename)
print(f"Columns: {list(df.columns)}")
print(df.head(10))