from pathlib import Path
import pandas as pd
from dash import Dash, html, dcc, dash_table, Input, Output
import plotly.express as px
import subprocess
import sys
import os

# Paths
PROJECT_ROOT = Path(__file__).resolve().parent
CODE_DIR = PROJECT_ROOT / "code"

# Files to exclude
EXCLUDED_FILES = {
    "f1_data_pipeline.py",
    "tyres_Q.py"
}

# Only run once (prevents Dash debug double-run)
if os.environ.get("WERKZEUG_RUN_MAIN") == "true":
    # Run all valid Python files
    for py_file in CODE_DIR.glob("*.py"):
        if py_file.name in EXCLUDED_FILES:
            continue

        print(f"Running: {py_file.name}")

        result = subprocess.run(
            [sys.executable, str(py_file)],
            cwd=PROJECT_ROOT
        )

        if result.returncode != 0:
            raise RuntimeError(f"Failed while running {py_file.name}")
    
# Load data
lap_stats = pd.read_csv(PROJECT_ROOT / "data" / "csvs" / "lap_speed_stats.csv")
tyres = pd.read_csv(PROJECT_ROOT / "data" / "csvs" / "tyre_stints.csv")
overtakes = pd.read_csv(PROJECT_ROOT / "data" / "csvs" / "overtakes.csv")

# Init app
app = Dash(__name__)
app.title = "F1 Data Dashboard"

# -------- Layout --------
app.layout = html.Div([
    dcc.Location(id="url"),

    html.H1("F1 Data Dashboard"),

    html.Div([
        dcc.Link("Home", href="/"),
        html.Span(" | "),
        dcc.Link("Lap Speeds", href="/lap-speeds"),
        html.Span(" | "),
        dcc.Link("Tyre Stints", href="/tyres"),
        html.Span(" | "),
        dcc.Link("Overtakes", href="/overtakes"),
    ]),

    html.Hr(),

    html.Div(id="page-content")
])

# -------- Pages --------

def home_page():
    return html.Div([
        html.H2("Welcome"),
        html.P("F1 race analysis dashboard."),
        html.Ul([
            html.Li("Lap speed statistics"),
            html.Li("Tyre strategies"),
            html.Li("Overtakes tracking")
        ])
    ])

def lap_speed_page():
    fig = px.line(
        lap_stats,
        x="LapNumber",
        y="AvgSpeed",
        title="Average Speed per Lap"
    )

    fig.add_scatter(
        x=lap_stats["LapNumber"],
        y=lap_stats["StdDevAbove"],
        mode="lines",
        name="+1 Std Dev"
    )

    fig.add_scatter(
        x=lap_stats["LapNumber"],
        y=lap_stats["StdDevBelow"],
        mode="lines",
        name="-1 Std Dev"
    )

    return html.Div([
        html.H2("Lap Speed Analysis"),
        dcc.Graph(figure=fig),

        dash_table.DataTable(
            data=lap_stats.to_dict("records"),
            page_size=10
        )
    ])

def tyre_page():
    max_lap = int(tyres["LapEnd"].max())

    compound_colors = {
        "SOFT": "#FF0000",
        "MEDIUM": "#FFED01",
        "HARD": "#E8E8E8",
        "INTERMEDIATE": "#4EA72E",
        "WET": "#4D93D9"
    }

    fig = px.bar(
        tyres,
        x="StintLength",
        y="DriverName",
        color="Compound",
        orientation="h",
        base="LapStart",
        hover_data=[
            "LapStart",
            "LapEnd",
            "Compound"
        ],
        title="Tyre Stints",
        color_discrete_map=compound_colors
    )

    # Bar borders
    fig.update_traces(
        marker_line_color="black",
        marker_line_width=1
    )

    fig.update_layout(
        xaxis_title="Lap",
        yaxis_title="Driver",
        barmode="stack",
        # Axis limits
        xaxis=dict(
            range=[1, max_lap]
        ),
        # Spacing between rows
        bargap=0.6,
        # Dark graph background
        plot_bgcolor="#262626",
        paper_bgcolor="#262626",
        # White text for visibility
        font=dict(
            color="white"
        )
    )

    return html.Div(
        style={
            "backgroundColor": "#808080",
            "padding": "20px",
            "minHeight": "100vh"
        },
        children=[
            html.H2(
                "Tyre Strategy",
                style={"color": "white"}
            ),
            dcc.Graph(figure=fig),
            dash_table.DataTable(
                data=tyres.to_dict("records"),
                page_size=10
            )
        ]
    )

def overtakes_page():
    fig = px.scatter(
        overtakes,
        x="X",
        y="Y",
        color="OvertakingDriverName",
        hover_data=["OvertakenDriverName"],
        title="Overtakes Map"
    )

    return html.Div([
        html.H2("Overtakes"),
        dcc.Graph(figure=fig),

        dash_table.DataTable(
            data=overtakes.to_dict("records"),
            page_size=10
        )
    ])

# -------- Routing --------

@app.callback(
    Output("page-content", "children"),
    Input("url", "pathname")
)
def display_page(pathname):
    if pathname == "/lap-speeds":
        return lap_speed_page()
    elif pathname == "/tyres":
        return tyre_page()
    elif pathname == "/overtakes":
        return overtakes_page()
    else:
        return home_page()

# -------- Run --------

if __name__ == "__main__":
    app.run(debug=True)