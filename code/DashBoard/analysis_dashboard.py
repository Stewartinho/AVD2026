import sys
from pathlib import Path
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
from dash import Dash, html, dcc, Input, Output, State
import dash_bootstrap_components as dbc

# Add root directory to sys.path to bypass namespace clashes
PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.append(str(PROJECT_ROOT))

from f1_code.utils import (
    get_gp_folders,
    format_gp_name,
    get_race_folder,
    load_ff1_pickle,
    build_driver_map,
    build_team_map,
    build_team_color_map,
    build_driver_color_map,
)

GP_FOLDERS = get_gp_folders()
GP_NAME_MAP = {
    format_gp_name(folder.name): folder.name
    for folder in GP_FOLDERS
}

GP_OPTIONS = [
    {
        "label": f"🏁 {gp_name}",
        "value": gp_name
    }
    for gp_name in GP_NAME_MAP.keys()
]

# --------------------------------------------------
# Global team / driver colours from first GP
# --------------------------------------------------
first_gp_folder = GP_FOLDERS[0]
race_folder = get_race_folder(first_gp_folder)
driver_info = load_ff1_pickle(race_folder, "driver_info.ff1pkl")

TEAM_COLORS = build_team_color_map(driver_info)
team_colors = build_driver_color_map(driver_info)

def get_driver_color(driver_name, team_name=None):
    if isinstance(team_name, str):
        for key, value in TEAM_COLORS.items():
            if key in team_name:
                return value
    return team_colors.get(driver_name, "#FFFFFF")

def load_csv(gp_name, filename):
    folder_name = GP_NAME_MAP[gp_name]
    csv_path = (
        PROJECT_ROOT /
        "data" /
        "csvs" /
        "2025" /
        folder_name /
        filename
    )
    return pd.read_csv(csv_path)

def build_race_order(lap_details_df):
    df = lap_details_df.sort_values("Time")
    classification = (
        df.groupby("DriverName")
        .tail(1)[[
            "DriverName",
            "LapNumber",
            "Time"
        ]]
        .rename(columns={
            "LapNumber": "MaxLap",
            "Time": "FinalTime"
        })
    )
    classification = classification.sort_values(
        by=["MaxLap", "FinalTime"],
        ascending=[False, True]
    )
    return classification["DriverName"].tolist()

def load_gp_data(gp_name):
    return {
        "lap_stats": load_csv(gp_name, "lap_speed_stats.csv"),
        "tyres": load_csv(gp_name, "tyre_stints.csv"),
        "overtakes": load_csv(gp_name, "overtakes.csv"),
        "lap_details": load_csv(gp_name, "lap_details.csv")
    }

def get_analysis_layout():
    return dbc.Container([
        dcc.Store(id="analysis-route", data="lap-speeds"),

        # SLEEK TOP HEADER BLOCK
        dbc.Row([
            dbc.Col(
                html.Div([
                    html.H2("F1 Dynamic Race Insights", className="text-center my-2", style={"fontFamily": "F1 Title", "color": "#111827"}),
                    html.P("Analyze lap timing speeds, compound strategies, and overtakes map telemetry side-by-side.", className="text-center text-muted mb-4")
                ]),
                width=12
            )
        ]),

        # PRIMARY HORIZONTAL PANEL
        dbc.Row([
            # Control Card Column
            dbc.Col([
                dbc.Card([
                    dbc.CardHeader(html.H5("Selector Panel", className="m-0", style={"color": "#FF1801", "fontWeight": "bold"})),
                    dbc.CardBody([
                        html.Label("1. Select Grand Prix Venue", style={"color": "#4B5563", "fontWeight": "bold"}),
                        dcc.Dropdown(
                            id="analysis-gp-selector",
                            options=GP_OPTIONS,
                            value=GP_OPTIONS[0]["value"] if GP_OPTIONS else None,
                            clearable=False,
                            style={"color": "black", "marginBottom": "20px"}
                        ),
                        
                        html.Label("2. Navigate Insights", style={"color": "#4B5563", "fontWeight": "bold"}),
                        html.Div([
                            dbc.Button("⏱️ Lap Speed Stats", color="danger", className="w-100 mb-2", id="btn-lap-speeds", style={"fontWeight": "bold"}),
                            dbc.Button("⚫ Tyre Strategies", color="secondary", className="w-100 mb-2", id="btn-tyres", style={"fontWeight": "bold"}),
                        ], style={"marginTop": "5px"})
                    ])
                ])
            ], md=3, className="mb-4"),

            # Dynamic Page Rendering Column
            dbc.Col([
                html.Div(id="analysis-page-content")
            ], md=9)
        ])
    ], fluid=True, style={"padding": "20px"})

# --- Routing & Page Handlers ---
def lap_speed_page(gp_name):
    data = load_gp_data(gp_name)
    lap_stats = data["lap_stats"]

    fig = px.line(
        lap_stats,
        x="LapNumber",
        y="AvgSpeed",
        title="Average Speed per Lap"
    )
    fig.update_traces(
        line=dict(color="#FF1801", width=3.5)
    )
    fig.add_scatter(
        x=lap_stats["LapNumber"],
        y=lap_stats["StdDevAbove"],
        mode="lines",
        name="+1 Std Dev Limit",
        line=dict(color="#1D4ED8", width=1.5, dash="dash")
    )
    fig.add_scatter(
        x=lap_stats["LapNumber"],
        y=lap_stats["StdDevBelow"],
        mode="lines",
        name="-1 Std Dev Limit",
        line=dict(color="#D97706", width=1.5, dash="dash")
    )
    fig.update_layout(
        template="plotly_white",
        plot_bgcolor="#F9FAFB",
        paper_bgcolor="#FFFFFF",
        font=dict(color="#111827", family="Inter"),
        margin=dict(l=40, r=40, t=60, b=40),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1)
    )
    return html.Div([
        dbc.Card([
            dbc.CardHeader(html.H4(f"⏱️ Lap Speed Analysis — {gp_name}", className="m-0", style={"color": "#111827", "fontFamily": "Rajdhani"})),
            dbc.CardBody([
                dcc.Graph(id="avg-speed-graph", figure=fig, config={'displayModeBar': False}),
                html.Hr(style={"borderColor": "#E5E7EB"}),
                dcc.Graph(id="lap-detail-graph", config={'displayModeBar': False})
            ])
        ])
    ])

def tyre_page(gp_name):
    return html.Div([
        dbc.Card([
            dbc.CardHeader(html.H4(f"⚫ Tyre Strategy Tracker — {gp_name}", className="m-0", style={"color": "#111827", "fontFamily": "Rajdhani"})),
            dbc.CardBody([
                # Sorting Controls card
                dbc.Row([
                    dbc.Col([
                        html.Label("Sort Drivers By:", style={"color": "#4B5563", "fontWeight": "bold"}),
                        dcc.Dropdown(
                            id="tyre-sort-mode",
                            options=[
                                {"label": "🔤 Alphabetical Order", "value": "alphabetical"},
                                {"label": "🏁 Final Race Position", "value": "race"}
                            ],
                            value="race",
                            clearable=False,
                            style={"color": "black"}
                        )
                    ], md=6, className="mb-2"),
                    dbc.Col([
                        html.Label("Sort Direction:", style={"color": "#4B5563", "fontWeight": "bold", "display": "block"}),
                        dcc.RadioItems(
                            id="tyre-sort-direction",
                            options=[
                                {"label": " Ascending  ", "value": "asc"},
                                {"label": " Descending", "value": "desc"}
                            ],
                            value="desc",
                            inline=True,
                            style={"color": "#111827", "paddingTop": "8px"}
                        )
                    ], md=6, className="mb-2")
                ], style={"marginBottom": "20px", "backgroundColor": "#F9FAFB", "padding": "15px", "borderRadius": "8px", "border": "1px solid #E5E7EB"}),
                
                dcc.Graph(id="tyre-graph", config={'displayModeBar': False})
            ])
        ])
    ])

def register_analysis_callbacks(app):
    @app.callback(
        Output("analysis-route", "data"),
        [Input("btn-lap-speeds", "n_clicks"), Input("btn-tyres", "n_clicks")],
        State("analysis-route", "data"),
        prevent_initial_call=True
    )
    def update_route(clicks_lap, clicks_tyres, current_route):
        import dash
        ctx = dash.callback_context
        if not ctx.triggered:
            return current_route
        button_id = ctx.triggered[0]['prop_id'].split('.')[0]
        if button_id == "btn-lap-speeds":
            return "lap-speeds"
        elif button_id == "btn-tyres":
            return "tyres"
        return current_route

    # Callback A: Page routing
    @app.callback(
        Output("analysis-page-content", "children"),
        Input("analysis-route", "data"),
        Input("analysis-gp-selector", "value")
    )
    def display_analysis_page(route, gp_name):
        if route == "lap-speeds":
            return lap_speed_page(gp_name)
        elif route == "tyres":
            return tyre_page(gp_name)
        else:
            return lap_speed_page(gp_name)

    # Callback B: Update button active states based on route
    @app.callback(
        Output("btn-lap-speeds", "color"),
        Output("btn-tyres", "color"),
        Input("analysis-route", "data")
    )
    def update_btn_active(route):
        lap_color = "danger" if route == "lap-speeds" else "secondary"
        tyres_color = "danger" if route == "tyres" else "secondary"
        return lap_color, tyres_color

    # Callback C: Tyre Stint Horizontal Bar Graph
    @app.callback(
        Output("tyre-graph", "figure"),
        Input("analysis-gp-selector", "value"),
        Input("tyre-sort-mode", "value"),
        Input("tyre-sort-direction", "value")
    )
    def update_tyre_graph(gp_name, sort_mode, sort_direction):
        data = load_gp_data(gp_name)
        tyres = data["tyres"]
        lap_details = data["lap_details"]
        race_order = build_race_order(lap_details)
        max_lap = int(tyres["LapEnd"].max())

        compound_colors = {
            "SOFT": "#C20303",
            "MEDIUM": "#E4D729",
            "HARD": "#D1CECE",
            "INTERMEDIATE": "#4EA72E",
            "WET": "#4D93D9"
        }
        df = tyres.copy()
        
        # Sorting
        if sort_mode == "alphabetical":
            order = sorted(df["DriverName"].unique())
        else:
            order = race_order

        if sort_direction == "asc":
            order = list(reversed(order))

        fig = px.bar(
            df,
            x="StintLength",
            y="DriverName",
            color="Compound",
            orientation="h",
            base="LapStart",
            category_orders={"DriverName": order},
            hover_data=["LapStart", "LapEnd", "Compound"],
            color_discrete_map=compound_colors,
        )
        fig.update_traces(
            marker_line_color="#E5E7EB",
            marker_line_width=1.5
        )
        fig.update_layout(
            template="plotly_white",
            autosize=True,
            xaxis_title="Lap Number",
            yaxis_title=None,
            barmode="stack",
            xaxis=dict(range=[1, max_lap], gridcolor="#E5E7EB"),
            bargap=0.35,
            height=700,
            plot_bgcolor="#F9FAFB",
            paper_bgcolor="#FFFFFF",
            font=dict(color="#111827", family="Inter"),
            margin=dict(l=150, r=40, t=30, b=50),
            legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1)
        )

        driver_team_map = (
            df[["DriverName", "Team"]]
            .drop_duplicates()
            .set_index("DriverName")["Team"]
            .to_dict()
        )

        for tick in fig.layout.yaxis.categoryarray:
            team = driver_team_map.get(tick)
            color = get_driver_color(tick, team)
            fig.add_annotation(
                x=-0.02,
                y=tick,
                xref="paper",
                yref="y",
                text=f"<b>{tick}</b>",
                showarrow=False,
                xanchor="right",
                align="right",
                font=dict(color=color, size=12)
            )
        fig.update_yaxes(showticklabels=False, gridcolor="#E5E7EB")
        return fig

    # Callback D: Lap Hover Details classification bar
    @app.callback(
        Output("lap-detail-graph", "figure"),
        Input("analysis-gp-selector", "value"),
        Input("avg-speed-graph", "hoverData")
    )
    def update_lap_detail(gp_name, hoverData):
        data = load_gp_data(gp_name)
        lap_details = data["lap_details"]
        selected_lap = 1

        if hoverData:
            selected_lap = int(hoverData["points"][0]["x"])

        df = lap_details[lap_details["LapNumber"] == selected_lap].copy()
        
        # Sort fastest on top
        df = df.sort_values("Position", ascending=True)

        colors = []
        for _, row in df.iterrows():
            if row["IsFastestLap"]:
                colors.append("#9333EA")  # purple
            elif row["IsPersonalBest"]:
                colors.append("#059669")  # green
            else:
                colors.append("#DC2626")  # red

        fig = px.bar(
            df,
            x="LapSpeedMetric",
            y="DriverName",
            orientation="h",
            text="LapSeconds"
        )
        fig.update_traces(
            marker_color=colors,
            marker_line_color="#E5E7EB",
            marker_line_width=1
        )
        fig.update_layout(
            template="plotly_white",
            yaxis=dict(autorange="reversed", gridcolor="#E5E7EB"),
            xaxis=dict(gridcolor="#E5E7EB"),
            plot_bgcolor="#F9FAFB",
            paper_bgcolor="#FFFFFF",
            font=dict(color="#111827", family="Inter"),
            title={
                "text": f"Lap {selected_lap} Speed Classification (Purple = Fastest, Green = PB, Red = Regular)",
                "y": 0.95, "x": 0.5, "xanchor": "center",
                "font": {"family": "Rajdhani", "size": 16, "color": "#111827"}
            },
            height=600,
            margin=dict(l=150, r=40, t=80, b=40)
        )

        driver_team_map = (
            df[["DriverName", "Team"]]
            .drop_duplicates()
            .set_index("DriverName")["Team"]
            .to_dict()
        )

        for tick in df["DriverName"]:
            team = driver_team_map.get(tick)
            color = get_driver_color(tick, team)
            fig.add_annotation(
                x=-0.02,
                y=tick,
                xref="paper",
                yref="y",
                text=f"<b>{tick}</b>",
                showarrow=False,
                xanchor="right",
                font=dict(color=color, size=12)
            )
        fig.update_yaxes(showticklabels=False)
        return fig
