from pathlib import Path
import os
import sys
import subprocess


# Add root directory and modular Dashboard folder to sys.path
PROJECT_ROOT = Path(__file__).resolve().parent
sys.path.append(str(PROJECT_ROOT))
sys.path.append(str(PROJECT_ROOT / "code" / "DashBoard"))

# Ensure CSVs are generated on initial startup
CODE_DIR = PROJECT_ROOT / "f1_code"
EXCLUDED_FILES = {"f1_data_pipeline.py", "tyres_Q.py"}

# Check if 2025 CSV files already exist in data/csvs
csvs_exist = False
csvs_dir = PROJECT_ROOT / "data" / "csvs" / "2025"
if csvs_dir.exists():
    # If there is at least one subfolder containing the key CSV outputs, assume generation is complete
    subfolders = [p for p in csvs_dir.iterdir() if p.is_dir()]
    if subfolders:
        first_sub = subfolders[0]
        csvs_exist = (
            (first_sub / "lap_details.csv").exists() and
            (first_sub / "overtakes.csv").exists() and
            (first_sub / "tyre_stints.csv").exists() and
            (first_sub / "lap_speed_stats.csv").exists()
        )

# Run data generation scripts in f1_code folder only if they do not exist
if not csvs_exist and CODE_DIR.exists():
    for py_file in CODE_DIR.glob("*.py"):
        if py_file.name in EXCLUDED_FILES:
            continue

        print(f"Initializing data: Running {py_file.name}...")
        result = subprocess.run(
            [sys.executable, str(py_file)],
            cwd=PROJECT_ROOT
        )
        if result.returncode != 0:
            print(f"Warning: Pipeline script {py_file.name} completed with non-zero exit code.")
else:
    print("Race statistics CSVs already exist. Skipping data pipeline generation.")

from dash import Dash, html, dcc, Input, Output
import dash_bootstrap_components as dbc

# Import Modular Dashboards directly from appended sys.path
from telemetry_dashboard import get_telemetry_layout, register_telemetry_callbacks
from map_dashboard import get_map_layout, register_map_callbacks
from comparison_dashboard import get_comparison_layout, register_comparison_callbacks
from analysis_dashboard import get_analysis_layout, register_analysis_callbacks

# Create main Dash App
app = Dash(__name__, external_stylesheets=[dbc.themes.FLATLY], suppress_callback_exceptions=True)
app.title = "F1 Analytics Dashboard"

app.layout = html.Div([
    dbc.NavbarSimple(
        brand="🏎️ F1 Analytics Dashboard",
        brand_style={"color": "#FF1801", "fontWeight": "bold", "fontSize": "24px"},
        color="#111111",
        dark=True,
        fluid=True,
        style={"borderBottom": "2px solid #FF1801"}
    ),
    dbc.Container([
        dbc.Tabs([
            dbc.Tab(label="Telemetry & Overtakes", tab_id="tab-telemetry"),
            dbc.Tab(label="Locations & Standings Map", tab_id="tab-map"),
            dbc.Tab(label="Driver & Team Comparisons", tab_id="tab-comparison"),
            dbc.Tab(label="Stints & Speeds Analysis", tab_id="tab-analysis"),
        ], id="main-tabs", active_tab="tab-telemetry", className="mt-3"),
        
        html.Div(id="tab-content", className="mt-4")
    ], fluid=True)
], style={"minHeight": "100vh"})

# Tab Switching Callback
@app.callback(
    Output("tab-content", "children"),
    Input("main-tabs", "active_tab")
)
def render_tab_content(active_tab):
    if active_tab == "tab-telemetry":
        return get_telemetry_layout()
    elif active_tab == "tab-map":
        return get_map_layout()
    elif active_tab == "tab-comparison":
        return get_comparison_layout()
    elif active_tab == "tab-analysis":
        return get_analysis_layout()
    return html.Div("Tab not found.")

# Register all sub-dashboard callbacks
register_telemetry_callbacks(app)
register_map_callbacks(app)
register_comparison_callbacks(app)
register_analysis_callbacks(app)

if __name__ == '__main__':
    app.run(debug=True, port=8050)