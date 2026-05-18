import sys
from pathlib import Path
sys.path.append(str(Path(__file__).resolve().parents[2]))

import pandas as pd
from dash import Dash, dcc, html, Input, Output
import dash_bootstrap_components as dbc

# --- Import modular helpers ---
from data_loader import get_available_races, load_race_data, get_telemetry_for_driver
from plots import create_track_fig, create_combined_speed_fig

def get_telemetry_layout():
    return dbc.Container([
        dbc.Row([
            dbc.Col(
                html.Div([
                    html.H2("F1 Telemetry Comparison Dashboard", className="text-center my-2", style={"fontFamily": "F1 Title", "color": "#111827"}),
                ]),
                width=12
            )
        ]),
        
        dbc.Row([
            # Selection Area
            dbc.Col([
                html.H4("Compare Side-by-Side", style={"color": "#FF1801", "fontWeight": "bold"}),
                dbc.Row([
                    dbc.Col([
                        html.Label("Select Race", style={"color": "#4B5563", "fontWeight": "bold"}),
                        dcc.Dropdown(
                            id='race-dropdown', 
                            options=get_available_races(), 
                            value=get_available_races()[0] if get_available_races() else None,
                            style={"color": "black"}
                        ),
                    ], width=4),
                    dbc.Col([
                        html.Label("Driver 1", style={"color": "#4B5563", "fontWeight": "bold"}),
                        dcc.Dropdown(id='driver-1-dropdown', style={"color": "black"}),
                    ], width=4),
                    dbc.Col([
                        html.Label("Driver 2", style={"color": "#4B5563", "fontWeight": "bold"}),
                        dcc.Dropdown(id='driver-2-dropdown', style={"color": "black"}),
                    ], width=4),
                ]),
                dbc.Row([
                    dbc.Col(dbc.Checklist(
                        options=[
                            {"label": "Show Braking Zones", "value": "brakes"},
                            {"label": "Show Overtakes", "value": "overtakes"}
                        ],
                        value=[], id="map-toggles", inline=True, switch=True, className="mt-3",
                        style={"color": "#111827"}
                    ))
                ])
            ], width=12, className="mb-4")
        ]),

        dbc.Row([
            # Single Comparison Track Graph
            dbc.Col([
                dcc.Graph(id='track-map-combined', style={'height': '500px'})
            ], width=12),
        ]),
        
        dbc.Row([
            # Combined Speed Profile
            dbc.Col([
                dcc.Graph(id='speed-profile-combined', style={'height': '350px'})
            ], width=12),
        ]),
        
        dcc.Store(id='telemetry-store-1'),
        dcc.Store(id='telemetry-store-2'),
        dcc.Store(id='brake-zones-1'),
        dcc.Store(id='brake-zones-2'),
    ], fluid=True, style={"padding": "20px"})


def register_telemetry_callbacks(app):
    # Update Driver list when Race is selected
    @app.callback(
        [Output('driver-1-dropdown', 'options'), Output('driver-1-dropdown', 'value'),
         Output('driver-2-dropdown', 'options'), Output('driver-2-dropdown', 'value')],
        Input('race-dropdown', 'value')
    )
    def update_drivers(race):
        if not race: return [], None, [], None
        car_data, _, _ = load_race_data(race)
        if car_data:
            drivers = list(car_data.keys())
            d1 = drivers[0] if len(drivers) > 0 else None
            d2 = drivers[1] if len(drivers) > 1 else d1
            return drivers, d1, drivers, d2
        return [], None, [], None

    # Load Telemetry to Store
    @app.callback(
        [Output('telemetry-store-1', 'data'), Output('brake-zones-1', 'data')],
        [Input('race-dropdown', 'value'), Input('driver-1-dropdown', 'value')]
    )
    def load_data_1(race, driver):
        if not race or not driver: return None, None
        car, pos, laps = load_race_data(race)
        res = get_telemetry_for_driver(car, pos, laps, driver)
        if res:
            df, _ = res
            return df.to_dict('records'), df[df['Brake'] == True].to_dict('records')
        return None, None

    @app.callback(
        [Output('telemetry-store-2', 'data'), Output('brake-zones-2', 'data')],
        [Input('race-dropdown', 'value'), Input('driver-2-dropdown', 'value')]
    )
    def load_data_2(race, driver):
        if not race or not driver: return None, None
        car, pos, laps = load_race_data(race)
        res = get_telemetry_for_driver(car, pos, laps, driver)
        if res:
            df, _ = res
            return df.to_dict('records'), df[df['Brake'] == True].to_dict('records')
        return None, None

    @app.callback(
        [Output('track-map-combined', 'figure'), Output('speed-profile-combined', 'figure')],
        [Input('telemetry-store-1', 'data'), Input('brake-zones-1', 'data'), 
         Input('telemetry-store-2', 'data'), Input('brake-zones-2', 'data'), 
         Input('map-toggles', 'value'), Input('race-dropdown', 'value'),
         Input('speed-profile-combined', 'hoverData'),
         Input('driver-1-dropdown', 'value'), Input('driver-2-dropdown', 'value')]
    )
    def update_graphs_combined(data1, brakes1, data2, brakes2, toggles, race, hover, driver1, driver2):
        show_brakes = "brakes" in (toggles or [])
        show_overtakes = "overtakes" in (toggles or [])
        
        overtakes_df = None
        if show_overtakes and race:
            PROJECT_ROOT = Path(__file__).resolve().parents[2]
            csv_path = PROJECT_ROOT / "data" / "csvs" / "2025" / race / "overtakes.csv"
            if csv_path.exists():
                overtakes_df = pd.read_csv(csv_path)
                
        track_fig = create_track_fig(
            data1, brakes1, data2, brakes2, 
            show_brakes, overtakes_df, show_overtakes, hover, "Combined Track Map",
            driver1, driver2
        )
        speed_fig = create_combined_speed_fig(data1, data2, driver1, driver2, "Combined Speed Profile")
        return track_fig, speed_fig
