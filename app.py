from pathlib import Path
import pandas as pd

from dash import Dash, html, dcc, dash_table, Input, Output
import plotly.express as px

# Paths
PROJECT_ROOT = Path(__file__).resolve().parent

# Load data
lap_stats = pd.read_csv(PROJECT_ROOT / "lap_speed_stats.csv")
tyres = pd.read_csv(PROJECT_ROOT / "tyre_stints.csv")
overtakes = pd.read_csv(PROJECT_ROOT / "overtakes.csv")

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
    fig = px.bar(
        tyres,
        x="LapStart",
        y="DriverName",
        color="Compound",
        orientation="h",
        title="Tyre Stints"
    )

    return html.Div([
        html.H2("Tyre Strategy"),
        dcc.Graph(figure=fig),

        dash_table.DataTable(
            data=tyres.to_dict("records"),
            page_size=10
        )
    ])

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