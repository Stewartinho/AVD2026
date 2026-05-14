from pathlib import Path
import pandas as pd
from dash import Dash, html, dcc, dash_table, Input, Output
import plotly.express as px
import subprocess
import sys
import os
import pickle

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
lap_details = pd.read_csv(
    PROJECT_ROOT / "data" / "csvs" / "lap_details.csv"
)

with open(
    PROJECT_ROOT / "data" / "cache" / "2023" /
    "2023-03-05_Bahrain_Grand_Prix" /
    "2023-03-05_Race" /
    "_extended_timing_data.ff1pkl",
    "rb"
) as f:
    extended_timing = pickle.load(f)["data"]

lap_df = extended_timing[0].copy()
# Ensure consistent types
lap_df["Driver"] = lap_df["Driver"].astype(str)
# Keep only rows with valid lap numbers
lap_df = lap_df[
    lap_df["NumberOfLaps"].notna()
].copy()
# Build finishing classification
classification = (
    lap_df.groupby("Driver")
    .agg(
        MaxLap=("NumberOfLaps", "max"),
        FinalTime=("Time", "max")
    )
    .reset_index()
)
# Sort:
# 1. Highest lap first
# 2. Lowest time first
classification = classification.sort_values(
    by=["MaxLap", "FinalTime"],
    ascending=[False, True]
)
# Driver name map
driver_name_map = (
    tyres[["Driver", "DriverName"]]
    .drop_duplicates()
)
driver_name_map["Driver"] = (
    driver_name_map["Driver"].astype(str)
)
classification = classification.merge(
    driver_name_map,
    on="Driver",
    how="left"
)
# Final race order
race_order = classification["DriverName"].tolist()

team_colors = {
    "Max VERSTAPPEN": "#3671C6",
    "Sergio PEREZ": "#3671C6",

    "Lewis HAMILTON": "#27F4D2",
    "George RUSSELL": "#27F4D2",

    "Charles LECLERC": "#E80020",
    "Carlos SAINZ": "#E80020",

    "Lando NORRIS": "#FF8000",
    "Oscar PIASTRI": "#FF8000",

    "Fernando ALONSO": "#229971",
    "Lance STROLL": "#229971",

    "Pierre GASLY": "#00AEFF",
    "Esteban OCON": "#00AEFF",

    "Alexander ALBON": "#1857CE",
    "Logan SARGEANT": "#1857CE",

    "Yuki TSUNODA": "#437CD1",
    "Nyck DE VRIES": "#437CD1",

    "Valtteri BOTTAS": "#7C2437",
    "ZHOU Guanyu": "#7C2437",

    "Nico HULKENBERG": "#CCCCCC",
    "Kevin MAGNUSSEN": "#CCCCCC",
}


# Init app
app = Dash(__name__)
app.title = "F1 Data Dashboard"

# -------- Layout --------
app.layout = html.Div([
    dcc.Location(id="url"),

    html.H1(
        "F1 Data Dashboard",
        style={
            "fontFamily": "F1 Title",
            "color": "red",
            "paddingLeft": "20px"
        }
    ),
    html.Div([
        dcc.Link(
            "Home",
            href="/",
            style={"fontFamily": "F1 Turbo"}
        ),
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
    fig.update_traces(
        line=dict(
            color="#000000",
            width=3
        )
    )
    fig.add_scatter(
        x=lap_stats["LapNumber"],
        y=lap_stats["StdDevAbove"],
        mode="lines",
        name="+1 Std Dev",
        line=dict(
            color="#FFFF00",
            width=2
        )
    )
    fig.add_scatter(
        x=lap_stats["LapNumber"],
        y=lap_stats["StdDevBelow"],
        mode="lines",
        name="-1 Std Dev",
        line=dict(
            color="#FFFF00",
            width=2
        )
    )
    fig.update_layout(
        plot_bgcolor="#262626",
        paper_bgcolor="#262626",
        font=dict(color="white")
    )
    return html.Div([
        html.H2("Lap Speed Analysis"),
        dcc.Graph(
            id="avg-speed-graph",
            figure=fig
        ),
        dcc.Graph(
            id="lap-detail-graph"
        )
    ])
def tyre_page():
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
            # Sorting controls
            html.Div([
                html.Label(
                    "Sort",
                    style={
                        "color": "white",
                        "fontWeight": "bold",
                        "marginRight": "10px"
                    }
                ),
                dcc.Dropdown(
                    id="tyre-sort-mode",
                    options=[
                        {
                            "label": "Alphabetical",
                            "value": "alphabetical"
                        },
                        {
                            "label": "Race Position",
                            "value": "race"
                        }
                    ],
                    value="race",
                    clearable=False,
                    style={
                        "width": "220px",
                        "display": "inline-block",
                        "marginRight": "20px"
                    }
                ),
               dcc.RadioItems(
                    id="tyre-sort-direction",
                    options=[
                        {
                            "label": "↑ Ascending",
                            "value": "asc"
                        },
                        {
                            "label": "↓ Descending",
                            "value": "desc"
                        }
                    ],
                    value="desc",
                    inline=True,
                    style={
                        "color": "white"
                    }
                )
            ], style={"marginBottom": "20px"}),
            dcc.Graph(id="tyre-graph"),
        ]
    )
@app.callback(
    Output("tyre-graph", "figure"),
    Input("tyre-sort-mode", "value"),
    Input("tyre-sort-direction", "value")
)
def update_tyre_graph(sort_mode, sort_direction):

    max_lap = int(tyres["LapEnd"].max())
    compound_colors = {
        "SOFT": "#C20303",
        "MEDIUM": "#E4D729",
        "HARD": "#D1CECE",
        "INTERMEDIATE": "#4EA72E",
        "WET": "#4D93D9"
    }
    df = tyres.copy()
    df["DriverColor"] = df["DriverName"].map(team_colors)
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
        category_orders={
            "DriverName": order
        },
        hover_data=[
            "LapStart",
            "LapEnd",
            "Compound"
        ],
        color_discrete_map=compound_colors,
    )
    fig.update_traces(
        marker_line_color="grey",
        marker_line_width=3
    )
    fig.update_layout(
        autosize=True,
        #width=1400,
        xaxis_title="Lap",
        yaxis_title=None,
        barmode="stack",
        xaxis=dict(
            range=[1, max_lap]
        ),
        # More vertical space between rows
        bargap=0.55,
        # Larger chart height
        height=1000,
        # Dark backgrounds
        plot_bgcolor="#3A3A3A",
        paper_bgcolor="#262626",
        # White text
        font=dict(color="white"),
        margin=dict(
            l=220,
            r=40,
            t=80,
            b=50
            )
        )
    for tick in fig.layout.yaxis.categoryarray:
        color = team_colors.get(tick, "#FFFFFF")

        fig.add_annotation(
            x=-0.02,
            y=tick,
            xref="paper",
            yref="y",
            text=f"<b>{tick}</b>",
            showarrow=False,
            xanchor="right",
            align="right",
            font=dict(
                color=color,
                size=13
            )
        )
    fig.update_yaxes(showticklabels=False)
        # Ensure labels fully visible
    return fig

@app.callback(
    Output("lap-detail-graph", "figure"),
    Input("avg-speed-graph", "hoverData")
)
def update_lap_detail(hoverData):

    selected_lap = 1

    if hoverData:
        selected_lap = int(
            hoverData["points"][0]["x"]
        )

    df = lap_details[
        lap_details["LapNumber"] == selected_lap
    ].copy()

    # Sort fastest on top
    df = df.sort_values(
        "Position",
        ascending=True
    )

    # Colour logic
    colors = []

    for _, row in df.iterrows():

        if row["IsFastestLap"]:
            colors.append("#A020F0")  # purple

        elif row["IsPersonalBest"]:
            colors.append("#00FF00")  # green

        else:
            colors.append("#FF0000")  # red

    fig = px.bar(
        df,
        x="LapSpeedMetric",
        y="DriverName",
        orientation="h",
        text="LapSeconds"
    )

    fig.update_traces(
        marker_color=colors,
        marker_line_color="black",
        marker_line_width=1
    )

    fig.update_layout(
        yaxis=dict(
            autorange="reversed"
        ),

        plot_bgcolor="#262626",
        paper_bgcolor="#262626",

        font=dict(color="white"),

        title=f"Lap {selected_lap} Classification",

        height=900,

        margin=dict(
            l=240,
            r=40,
            t=80,
            b=40
        )
    )

    # Team-coloured names
    for tick in df["DriverName"]:

        color = team_colors.get(
            tick,
            "#FFFFFF"
        )

        fig.add_annotation(
            x=-0.02,
            y=tick,
            xref="paper",
            yref="y",
            text=f"<b>{tick}</b>",
            showarrow=False,
            xanchor="right",
            font=dict(
                color=color,
                size=13
            )
        )

    fig.update_yaxes(showticklabels=False)

    return fig

def overtakes_page():
    fig = px.scatter(
        overtakes,
        x="X",
        y="Y",
        color="OvertakingDriverName",
        hover_data=["OvertakenDriverName"],
        title="Overtakes Map"
    )
    fig.update_layout(
        plot_bgcolor="#8D8D8D",
        paper_bgcolor="#1A1919",
        font=dict(color="white")
    )
    return html.Div([
        html.H2("Overtakes"),
        dcc.Graph(figure=fig)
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