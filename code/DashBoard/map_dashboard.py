import sys
from pathlib import Path
sys.path.append(str(Path(__file__).resolve().parents[2]))

import pandas as pd
from dash import Dash, html, dcc, Input, Output
import plotly.express as px
import pickle
import unicodedata

# Paths
PROJECT_ROOT = Path(__file__).resolve().parents[2]
cache_dir = PROJECT_ROOT / "data" / "f1_cache" / "2025"
places_file = PROJECT_ROOT / "data" / "race_places.csv"

# Load race places
places = pd.read_csv(places_file, encoding="latin-1")

def clean_name(name):
    # Convert accented chars to ASCII equivalents, e.g. ã -> a
    nfkd = unicodedata.normalize('NFKD', name)
    cleaned = "".join([c for c in nfkd if not unicodedata.combining(c)])
    cleaned = cleaned.lower().replace(" ", "_")
    return "".join(c for c in cleaned if c.isalnum() or c == "_")

def find_matching_folder(race_name, folders):
    race_clean = clean_name(race_name)
    if 'paulo' in race_clean or 'paulo' in race_name.lower():
        for f in folders:
            if 'paulo' in f.lower():
                return f
    for f in folders:
        f_clean = clean_name(f)
        if race_clean in f_clean or f_clean in race_clean:
            return f
        words = race_clean.split("_")
        if len(words) >= 2:
            sub = "_".join(words[:2])
            if sub in f_clean:
                return f
    return None

def get_podium_for_race(race_name):
    if not cache_dir.exists():
        return None
    folders = [d.name for d in cache_dir.iterdir() if d.is_dir()]
    matched_folder = find_matching_folder(race_name, folders)
    if not matched_folder:
        return None
        
    race_path = cache_dir / matched_folder
    # Find _Race folder
    race_folders = list(race_path.glob("*_Race"))
    if not race_folders:
        return None
    race_folder_path = race_folders[0]
    
    lap_file = race_folder_path / "_extended_timing_data.ff1pkl"
    driver_file = race_folder_path / "driver_info.ff1pkl"
    
    if not lap_file.exists() or not driver_file.exists():
        return None
        
    with open(lap_file, 'rb') as f:
        extended_timing = pickle.load(f)["data"]
    with open(driver_file, 'rb') as f:
        driver_info = pickle.load(f)["data"]
        
    lap_df = extended_timing[0].copy()
    lap_df["Driver"] = lap_df["Driver"].astype(str)
    lap_df = lap_df[lap_df["NumberOfLaps"].notna()].copy()
    
    classification = (
        lap_df.groupby("Driver")
        .agg(
            MaxLap=("NumberOfLaps", "max"),
            FinalTime=("Time", "max")
        )
        .reset_index()
    )
    classification = classification.sort_values(
        by=["MaxLap", "FinalTime"],
        ascending=[False, True]
    ).reset_index(drop=True)
    
    podium = []
    for pos in range(min(3, len(classification))):
        driver_id = classification.loc[pos, 'Driver']
        info = driver_info.get(driver_id, {})
        podium.append({
            'Position': pos + 1,
            'Driver': info.get('FullName', f"Driver {driver_id}"),
            'Tla': info.get('Tla', driver_id),
            'Team': info.get('TeamName', 'Unknown'),
            'Color': f"#{info.get('TeamColour', 'CCCCCC')}"
        })
    return podium

def get_map_layout():
    fig = px.scatter_geo(
        places,
        lat="Latitude",
        lon="Longitude",
        hover_name="Race Name",
        hover_data={
            "Circuit Name": True,
            "Location": True,
            "Latitude": False,
            "Longitude": False
        },
        projection="natural earth",
        height=650
    )
    fig.update_geos(
        showcountries=True,
        countrycolor="#D1D5DB",
        showland=True,
        landcolor="#E5E7EB",
        showocean=True,
        oceancolor="#F3F4F6",
        showcoastlines=True,
        coastlinecolor="#BDC3C7",
        projection_type="natural earth",
        bgcolor="#FFFFFF"
    )
    fig.update_layout(
        margin=dict(l=0, r=0, t=0, b=0),
        template='plotly_white',
        paper_bgcolor="#FFFFFF",
        plot_bgcolor="#FFFFFF"
    )
    fig.update_traces(
        marker=dict(
            size=14,
            color="#FF1801",  # F1 Red Accent
            opacity=0.9,
            symbol="circle",
            line=dict(width=1.5, color="white")
        )
    )

    return html.Div(
        style={
            "padding": "20px",
            "fontFamily": "sans-serif",
            "color": "#111827"
        },
        children=[
            html.H2(
                "F1 2025 Race Locations & Standings Map",
                style={"color": "#111827", "marginBottom": "20px"}
            ),
            html.P(
                "Click on any race location pin on the map to display the official race podium standings parsed directly from FastF1 cache data.",
                style={"color": "#4B5563", "marginBottom": "20px"}
            ),
            html.Div(
                style={
                    "display": "flex",
                    "flexDirection": "row",
                    "gap": "20px",
                    "flexWrap": "wrap"
                },
                children=[
                    # Map section
                    html.Div(
                        style={
                            "flex": "2",
                            "minWidth": "600px",
                            "borderRadius": "8px",
                            "overflow": "hidden",
                            "border": "1px solid #E5E7EB"
                        },
                        children=[
                            dcc.Graph(
                                id="race-map-graph",
                                figure=fig,
                                config={"scrollZoom": True}
                            )
                        ]
                    ),
                    # Podium sidebar section
                    html.Div(
                        id="podium-sidebar",
                        style={
                            "flex": "1",
                            "minWidth": "300px",
                            "backgroundColor": "#FFFFFF",
                            "borderRadius": "8px",
                            "padding": "20px",
                            "border": "1px solid #E5E7EB",
                            "color": "#111827",
                            "boxShadow": "0 4px 6px -1px rgba(0,0,0,0.05)"
                        }
                    )
                ]
            )
        ]
    )


def register_map_callbacks(app):
    @app.callback(
        Output("podium-sidebar", "children"),
        Input("race-map-graph", "clickData")
    )
    def update_podium_sidebar(clickData):
        # Default to Australian Grand Prix
        race_name = "Australian Grand Prix"
        
        if clickData and "points" in clickData and len(clickData["points"]) > 0:
            race_name = clickData["points"][0]["hovertext"]
            
        race_info = places[places["Race Name"] == race_name]
        if race_info.empty:
            race_info = places[places["Race Name"].str.contains(race_name, case=False, na=False)]
            
        if not race_info.empty:
            circuit = race_info.iloc[0]["Circuit Name"]
            location = race_info.iloc[0]["Location"]
            round_num = race_info.iloc[0]["Round"]
        else:
            circuit = "Unknown Circuit"
            location = "Unknown Location"
            round_num = "?"
            
        podium = get_podium_for_race(race_name)
        
        header = html.Div(
            style={"borderBottom": "2px solid #FF1801", "paddingBottom": "10px", "marginBottom": "20px"},
            children=[
                html.Span(
                    f"ROUND {round_num}",
                    style={"color": "#FF1801", "fontWeight": "bold", "fontSize": "12px", "letterSpacing": "1.5px"}
                ),
                html.H3(
                    race_name,
                    style={"marginTop": "5px", "marginBottom": "5px", "fontWeight": "bold", "fontSize": "22px", "color": "#111827"}
                ),
                html.Div(
                    [
                        html.Span(f"📍 {circuit}", style={"color": "#4B5563", "fontSize": "13px", "display": "block"}),
                        html.Span(f"🏁 {location}", style={"color": "#6B7280", "fontSize": "12px"})
                    ]
                )
            ]
        )
        
        if not podium:
            content = html.Div(
                style={"textAlign": "center", "padding": "40px 10px", "color": "#6B7280"},
                children=[
                    html.Div("⚠️", style={"fontSize": "40px", "marginBottom": "10px"}),
                    html.Div("No race results or cache data found for this Grand Prix.")
                ]
            )
            return [header, content]
            
        podium_items = []
        medals = {
            1: ("🥇 1ST", "#D4AF37"), 
            2: ("🥈 2ND", "#7F8C8D"), 
            3: ("🥉 3RD", "#A0522D")  
        }
        
        for driver in podium:
            pos = driver['Position']
            label, medal_color = medals[pos]
            driver_color = driver['Color']
            if len(driver_color) < 7:
                driver_color = "#333333"
                
            podium_items.append(
                html.Div(
                    style={
                        "backgroundColor": "#F9FAFB",
                        "borderLeft": f"4px solid {driver_color}",
                        "borderRadius": "4px",
                        "padding": "12px 15px",
                        "marginBottom": "15px",
                        "display": "flex",
                        "flexDirection": "row",
                        "justifyContent": "space-between",
                        "alignItems": "center",
                        "boxShadow": "0 2px 4px rgba(0,0,0,0.05)"
                    },
                    children=[
                        html.Div(
                            children=[
                                html.Span(
                                    label,
                                    style={"color": medal_color, "fontWeight": "bold", "fontSize": "11px", "letterSpacing": "1px"}
                                ),
                                html.H4(
                                    driver['Driver'],
                                    style={"margin": "4px 0", "fontWeight": "bold", "fontSize": "16px", "color": "#111827"}
                                ),
                                html.Span(
                                    driver['Team'],
                                    style={"color": "#4B5563", "fontSize": "12px"}
                                )
                            ]
                        ),
                        html.Div(
                            style={
                                "fontSize": "14px",
                                "fontWeight": "bold",
                                "color": driver_color,
                                "backgroundColor": "rgba(0,0,0,0.03)",
                                "padding": "5px 10px",
                                "borderRadius": "4px",
                                "border": f"1px solid {driver_color}33"
                            },
                            children=driver['Tla']
                        )
                    ]
                )
            )
            
        return [header] + podium_items
