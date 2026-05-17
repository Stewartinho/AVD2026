from pathlib import Path
import pandas as pd
from dash import Dash, html, dcc, Input, Output
import plotly.express as px
import subprocess
import sys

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
        "label": gp_name,
        "value": gp_name
    }
    for gp_name in GP_NAME_MAP.keys()
]

# --------------------------------------------------
# Global team / driver colours
# --------------------------------------------------

first_gp_folder = GP_FOLDERS[0]

race_folder = get_race_folder(first_gp_folder)

driver_info = load_ff1_pickle(
    race_folder,
    "driver_info.ff1pkl"
)

TEAM_COLORS = build_team_color_map(driver_info)

team_colors = build_driver_color_map(driver_info)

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
    # Ensure chronological ordering
    df = lap_details_df.sort_values("Time")
    # Final recorded row per driver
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
    # FIA-style classification
    classification = classification.sort_values(
        by=["MaxLap", "FinalTime"],
        ascending=[False, True]
    )
    return classification["DriverName"].tolist()

def load_gp_data(gp_name):
    return {
        "lap_stats": load_csv(
            gp_name,
            "lap_speed_stats.csv"
        ),
        "tyres": load_csv(
            gp_name,
            "tyre_stints.csv"
        ),
        "overtakes": load_csv(
            gp_name,
            "overtakes.csv"
        ),
        "lap_details": load_csv(
            gp_name,
            "lap_details.csv"
        )
    }

# Paths
PROJECT_ROOT = Path(__file__).resolve().parent
CODE_DIR = PROJECT_ROOT / "f1_code"

# Files to exclude
EXCLUDED_FILES = {
    "f1_data_pipeline.py",
    "tyres_Q.py"
}


def get_driver_color(driver_name, team_name=None):
    if isinstance(team_name, str):
        for key, value in TEAM_COLORS.items():
            if key in team_name:
                return value
    return team_colors.get(
        driver_name,
        "#FFFFFF"
    )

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

    dcc.Dropdown(
        id="gp-selector",
        options=GP_OPTIONS,
        value=GP_OPTIONS[0]["value"] if GP_OPTIONS else None,
        clearable=False,
        style={
            "width": "350px",
            "marginBottom": "20px"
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
def tyre_page(gp_name):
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
    Input("gp-selector", "value"),
    Input("tyre-sort-mode", "value"),
    Input("tyre-sort-direction", "value")
)
def update_tyre_graph(gp_name,sort_mode, sort_direction):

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
    driver_team_map = (
        df[["DriverName", "Team"]]
        .drop_duplicates()
        .set_index("DriverName")["Team"]
        .to_dict()
    )
    for tick in fig.layout.yaxis.categoryarray:
        team = driver_team_map.get(tick)
        color = TEAM_COLORS.get(
            team,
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
    Input("gp-selector", "value"),
    Input("avg-speed-graph", "hoverData")
)
def update_lap_detail(gp_name,hoverData):

    data = load_gp_data(gp_name)
    lap_details = data["lap_details"]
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
    driver_team_map = (
        df[["DriverName", "Team"]]
        .drop_duplicates()
        .set_index("DriverName")["Team"]
        .to_dict()
    )

    for tick in df["DriverName"]:

        team = driver_team_map.get(tick)

        color = get_driver_color(
            tick,
            team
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

def overtakes_page(gp_name):

    data = load_gp_data(gp_name)
    overtakes = data["overtakes"]

    # --------------------------------------------------
    # Build driver -> team map
    # --------------------------------------------------

    race_folder = get_race_folder(
        Path("data/f1_cache/2025") /
        GP_NAME_MAP[gp_name]
    )

    driver_info = load_ff1_pickle(
        race_folder,
        "driver_info.ff1pkl"
    )

    driver_map = build_driver_map(driver_info)
    team_map = build_team_map(driver_info)

    # Reverse lookup:
    # Driver full name -> team
    full_name_team_map = {}

    for driver_id, full_name in driver_map.items():

        full_name_team_map[full_name] = (
            team_map.get(driver_id)
        )

    # --------------------------------------------------
    # Driver team colours
    # --------------------------------------------------

    overtakes["Team"] = (
        overtakes["OvertakingDriverName"]
        .map(full_name_team_map)
    )

    # --------------------------------------------------
    # Axis padding (15%)
    # --------------------------------------------------

    x_min = overtakes["X"].min()
    x_max = overtakes["X"].max()

    y_min = overtakes["Y"].min()
    y_max = overtakes["Y"].max()

    x_range = x_max - x_min
    y_range = y_max - y_min

    x_pad = x_range * 0.15
    y_pad = y_range * 0.15

    # --------------------------------------------------
    # Figure
    # --------------------------------------------------

    driver_color_map = {}

    for driver in overtakes["OvertakingDriverName"].unique():

        team = full_name_team_map.get(driver)
        color = "#FFFFFF"

        if isinstance(team, str):
            for key, value in TEAM_COLORS.items():
                if key in team:
                    color = value
                    break
        driver_color_map[driver] = color

    # --------------------------------------------------
    # Scatter plot
    # --------------------------------------------------

    fig = px.scatter(
        overtakes,
        x="X",
        y="Y",

        color="OvertakingDriverName",

        color_discrete_map=driver_color_map,

        hover_data={
            "OvertakingDriverName": True,
            "OvertakenDriverName": True,
            "Team": False,
            "X": False,
            "Y": False
        },

        title="Overtakes Map"
    )

    fig.update_traces(
        marker=dict(
            size=9,
            line=dict(
                color="black",
                width=1
            )
        )
    )

    # Equal X/Y scaling
    fig.update_yaxes(
        scaleanchor="x",
        scaleratio=1,
        range=[
            y_min - y_pad,
            y_max + y_pad
        ]
    )

    fig.update_xaxes(
        range=[
            x_min - x_pad,
            x_max + x_pad
        ]
    )

    fig.update_layout(
        plot_bgcolor="#8D8D8D",
        paper_bgcolor="#1A1919",
        font=dict(color="white"),
       # Square figure
        width=950,
        height=950,

        margin=dict(
            l=40,
            r=40,
            t=80,
            b=40
        ),

        showlegend=True
    )

    return html.Div([
        html.H2("Overtakes"),
        dcc.Graph(figure=fig)
    ])
# -------- Routing --------
@app.callback(
    Output("page-content", "children"),
    Input("url", "pathname"),
    Input("gp-selector", "value")
)
def display_page(pathname,gp_name):
    if pathname == "/lap-speeds":
        return lap_speed_page(gp_name)
    elif pathname == "/tyres":
        return tyre_page(gp_name)
    elif pathname == "/overtakes":
        return overtakes_page(gp_name)
    else:
        return home_page()
# -------- Run --------
if __name__ == "__main__":
    # -----------------------------------------
    # RUN DATA GENERATION ONCE
    # -----------------------------------------
    for py_file in CODE_DIR.glob("*.py"):
        if py_file.name in EXCLUDED_FILES:
            continue

        print(f"Running: {py_file.name}")

        result = subprocess.run(
            [sys.executable, str(py_file)],
            cwd=PROJECT_ROOT
        )
        if result.returncode != 0:
            raise RuntimeError(
                f"Failed while running {py_file.name}"
            )
    # -----------------------------------------
    # START DASH
    # -----------------------------------------
    app.run(
        debug=True,
        use_reloader=False
    )