import sys
from pathlib import Path
import pandas as pd
import numpy as np
import plotly.graph_objects as go
from dash import Dash, dcc, html, Input, Output, State
import dash_bootstrap_components as dbc

# Add root directory to sys.path to bypass built-in 'code' namespace clash
PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.append(str(PROJECT_ROOT))

# Import data loader helper
from data_loader import load_comparison_data

def get_comparison_layout():
    return dbc.Container([
        dbc.Row([
            dbc.Col(
                html.Div([
                    html.H2("Driver & Team Performance Comparison", className="text-center my-2", style={"fontFamily": "F1 Title", "color": "#111827"}),
                    html.P("Compare Starting Grid Positions versus Race Finishes side-by-side.", className="text-center text-muted mb-4")
                ]),
                width=12
            )
        ]),

        dbc.Row([
            # Sidebar Selector Control Column
            dbc.Col([
                dbc.Card([
                    dbc.CardHeader(html.H5("Dashboard Filters", className="m-0", style={"color": "#FF1801", "fontWeight": "bold"})),
                    dbc.CardBody([
                        html.Label("1. Select Comparison Level", style={"color": "#4B5563", "fontWeight": "bold"}),
                        dcc.Dropdown(
                            id='compare-level-dropdown',
                            options=[
                                {"label": "Drivers Comparison", "value": "drivers"},
                                {"label": "Teams Comparison", "value": "teams"}
                            ],
                            value="drivers",
                            clearable=False,
                            style={"color": "black", "marginBottom": "20px"}
                        ),

                        html.Label("2. Select Grand Prix Venue", style={"color": "#4B5563", "fontWeight": "bold"}),
                        dcc.Dropdown(
                            id='gp-select-dropdown',
                            # Options will be populated in callback
                            clearable=False,
                            style={"color": "black", "marginBottom": "20px"}
                        ),

                        html.Label("3. Select Drivers / Teams", style={"color": "#4B5563", "fontWeight": "bold"}),
                        dcc.Dropdown(
                            id='items-multi-dropdown',
                            multi=True,
                            placeholder="Select drivers or teams to plot...",
                            style={"color": "black", "marginBottom": "15px"}
                        ),
                        
                        dbc.Button(
                            "Select All",
                            id="select-all-btn",
                            color="secondary",
                            size="sm",
                            className="w-100",
                            style={"fontWeight": "bold"}
                        )
                    ])
                ])
            ], md=3, className="mb-4"),

            # Main Visualization Area
            dbc.Col([
                dbc.Row([
                    dbc.Col([
                        dcc.Graph(
                            id='dumbbell-dna-chart',
                            config={'displayModeBar': False},
                            style={"height": "650px", "backgroundColor": "#FFFFFF"}
                        )
                    ], lg=7, className="mb-4"),
                    
                    dbc.Col([
                        dcc.Graph(
                            id='waterfall-change-chart',
                            config={'displayModeBar': False},
                            style={"height": "650px", "backgroundColor": "#FFFFFF"}
                        )
                    ], lg=5, className="mb-4")
                ])
            ], md=9)
        ])
    ], fluid=True, style={"padding": "20px"})


def register_comparison_callbacks(app):
    # Callback 1: Populate GP options depending on available cache data
    @app.callback(
        Output('gp-select-dropdown', 'options'),
        Output('gp-select-dropdown', 'value'),
        Input('compare-level-dropdown', 'value') # Trigger on load
    )
    def populate_gps(level):
        df = load_comparison_data()
        if df.empty:
            return [], None
            
        unique_gps = sorted(df['GP'].unique())
        
        # Add "All Grands Prix" option first
        options = [{"label": "🏆 All Grands Prix (Accumulated Season View)", "value": "ALL"}]
        for gp in unique_gps:
            options.append({"label": f"🏁 {gp}", "value": gp})
            
        return options, "ALL"

    # Callback 2: Populate items multiselect options & defaults when GP or Category changes
    @app.callback(
        Output('items-multi-dropdown', 'options'),
        Output('items-multi-dropdown', 'value'),
        Input('compare-level-dropdown', 'value'),
        Input('gp-select-dropdown', 'value')
    )
    def populate_items(level, selected_gp):
        df = load_comparison_data()
        if df.empty:
            return [], []
            
        if selected_gp != "ALL":
            df = df[df['GP'] == selected_gp]
            
        if level == 'drivers':
            # Driver options: label is Name, value is TLA
            # Group by TLA to get distinct drivers
            drivers_df = df.groupby('Tla').first().reset_index()
            options = [{"label": f"{row['Driver']} ({row['Tla']})", "value": row['Tla']} for _, row in drivers_df.iterrows()]
            # Sort options alphabetically by label
            options = sorted(options, key=lambda x: x['label'])
            
            # Select top drivers by default (or all if <= 10)
            default_vals = [opt['value'] for opt in options]
            if len(default_vals) > 10:
                # Default select top 8 drivers (e.g. VER, NOR, LEC, PIA, HAM, SAI, RUS, GAS)
                priority_tlas = ["NOR", "VER", "LEC", "PIA", "RUS", "SAI", "HAM", "ALB", "TSU", "GAS"]
                default_vals = [tla for tla in priority_tlas if tla in default_vals]
                if not default_vals:
                    default_vals = [opt['value'] for opt in options[:8]]
        else:
            # Team options
            teams = sorted(df['Team'].unique())
            options = [{"label": team, "value": team} for team in teams]
            default_vals = [team for team in teams]
            
        return options, default_vals

    # Callback 3: Handle "Select All" button click
    @app.callback(
        Output('items-multi-dropdown', 'value', allow_duplicate=True),
        Input('select-all-btn', 'n_clicks'),
        State('items-multi-dropdown', 'options'),
        prevent_initial_call=True
    )
    def select_all_items(n_clicks, options):
        if not options:
            return []
        return [opt['value'] for opt in options]

    # Callback 4: Render Dumbbell (DNA) and Waterfall Charts
    @app.callback(
        Output('dumbbell-dna-chart', 'figure'),
        Output('waterfall-change-chart', 'figure'),
        Input('compare-level-dropdown', 'value'),
        Input('gp-select-dropdown', 'value'),
        Input('items-multi-dropdown', 'value')
    )
    def render_charts(level, selected_gp, selected_items):
        # Handle empty selection gracefully
        if not selected_items:
            empty_fig = go.Figure()
            empty_fig.update_layout(
                paper_bgcolor='#1A1919',
                plot_bgcolor='#1A1919',
                font={"color": "white"},
                xaxis={"visible": False},
                yaxis={"visible": False},
                annotations=[{
                    "text": "Please select at least one driver or team to display statistics.",
                    "xref": "paper", "yref": "paper",
                    "showarrow": False, "font": {"size": 16}
                }]
            )
            return empty_fig, empty_fig

        df_all = load_comparison_data()
        if df_all.empty:
            return go.Figure(), go.Figure()

        # Let's filter data for the charts
        if selected_gp != "ALL":
            df_gp = df_all[df_all['GP'] == selected_gp].copy()
            is_season = False
        else:
            df_gp = df_all.copy()
            is_season = True

        # Aggregate data if comparing Teams, or keep raw if Drivers
        if level == 'drivers':
            # Filter to selected drivers
            df_filtered = df_gp[df_gp['Tla'].isin(selected_items)].copy()
            
            if is_season:
                # Group by driver TLA to calculate averages across the season (excluding DNF/DNS/DSQ)
                # Compute average starting grid
                df_grid_avg = df_filtered.groupby('Tla')['Grid'].mean().reset_index()
                
                # Compute average finishing position (filtering out NaN finishes which are DNFs)
                df_finish_avg = df_filtered[df_filtered['Finish'].notna()].groupby('Tla')['Finish'].mean().reset_index()
                
                # Merge grid & finishes
                df_agg = pd.merge(df_grid_avg, df_finish_avg, on='Tla', how='left')
                
                # Sum of position changes (Grid - Finish) ONLY for races successfully finished
                df_finished_races = df_filtered[df_filtered['Finish'].notna()].copy()
                df_finished_races['Change'] = df_finished_races['Grid'] - df_finished_races['Finish']
                df_change_sum = df_finished_races.groupby('Tla')['Change'].sum().reset_index()
                
                df_agg = pd.merge(df_agg, df_change_sum, on='Tla', how='left')
                df_agg['Change'] = df_agg['Change'].fillna(0.0)
                
                # Add Name, Team name & Team Color back
                info_map = df_filtered.groupby('Tla').first().reset_index()
                df_plot = pd.merge(df_agg, info_map[['Tla', 'Driver', 'Team', 'TeamColor']], on='Tla', how='left')
                df_plot['Label'] = df_plot['Driver'] + " (" + df_plot['Tla'] + ")"
                df_plot['ID'] = df_plot['Tla']
            else:
                # Single GP
                df_plot = df_filtered.copy()
                df_plot['Label'] = df_plot['Driver'] + " (" + df_plot['Tla'] + ")"
                df_plot['ID'] = df_plot['Tla']
                
                # Single GP position change logic:
                # If finished: Grid - Finish
                # If DNF/DSQ: position is NaN. We treat their DNF as finishing 20th for change calc
                # If DNS: omit or change is 0
                changes = []
                for _, row in df_plot.iterrows():
                    if pd.notna(row['Finish']):
                        changes.append(row['Grid'] - row['Finish'])
                    elif row.get('dnf') or row.get('dsq'):
                        changes.append(row['Grid'] - 20) # Lost to the back
                    else:
                        changes.append(0) # DNS or no change
                df_plot['Change'] = changes
                
        else:
            # Teams comparison
            # Group by Team & GP first to get average starting & finishing positions of both drivers
            if is_season:
                # Average team grid per race, then average of that over the season
                df_team_races = df_gp.groupby(['Team', 'GP']).agg(
                    TeamGrid=('Grid', 'mean'),
                    TeamFinish=('Finish', lambda x: x.dropna().mean() if len(x.dropna()) > 0 else np.nan)
                ).reset_index()
                
                df_grid_avg = df_team_races.groupby('Team')['TeamGrid'].mean().reset_index()
                df_finish_avg = df_team_races[df_team_races['TeamFinish'].notna()].groupby('Team')['TeamFinish'].mean().reset_index()
                
                df_agg = pd.merge(df_grid_avg, df_finish_avg, on='Team', how='left')
                
                # Team position changes
                df_team_races['Change'] = df_team_races['TeamGrid'] - df_team_races['TeamFinish']
                df_change_sum = df_team_races[df_team_races['Change'].notna()].groupby('Team')['Change'].sum().reset_index()
                
                df_plot = pd.merge(df_agg, df_change_sum, on='Team', how='left')
                df_plot['Change'] = df_plot['Change'].fillna(0.0)
                df_plot['Grid'] = df_plot['TeamGrid']
                df_plot['Finish'] = df_plot['TeamFinish']
            else:
                # Single GP
                df_plot = df_gp.groupby('Team').agg(
                    Grid=('Grid', 'mean'),
                    Finish=('Finish', lambda x: x.dropna().mean() if len(x.dropna()) > 0 else 20.0) # DNF teams treated as finishing last
                ).reset_index()
                df_plot['Change'] = df_plot['Grid'] - df_plot['Finish']
                
            # Filter to selected teams
            df_plot = df_plot[df_plot['Team'].isin(selected_items)].copy()
            
            # Map Team Color back
            team_colors = df_gp.groupby('Team')['TeamColor'].first().reset_index()
            df_plot = pd.merge(df_plot, team_colors, on='Team', how='left')
            df_plot['Label'] = df_plot['Team']
            df_plot['ID'] = df_plot['Team']

        # Avoid empty dataset plots
        if df_plot.empty:
            return go.Figure(), go.Figure()

        # Sort the plot dataset so that drivers/teams are sorted by their finish position
        # Finished drivers at top, DNFs at bottom.
        # This keeps the Dumbbell Y-Axis perfectly ordered!
        df_plot = df_plot.sort_values(by='Finish', ascending=True).reset_index(drop=True)

        # ──────────────────────────────────────────────────────────────────────
        # 1. DUMBBELL (DNA) CHART RENDER
        # ──────────────────────────────────────────────────────────────────────
        fig_dumbbell = go.Figure()

        # Iterate over each row to add horizontal connect lines & dots
        for idx, row in df_plot.iterrows():
            grid = row['Grid']
            finish = row['Finish']
            color = row['TeamColor'] if pd.notna(row['TeamColor']) else '#FFFFFF'
            label = row['Label']
            
            # Check if this row is a retirement (DNF)
            is_dnf = not is_season and level == 'drivers' and (row.get('dnf') or row.get('dsq') or pd.isna(finish))
            
            if is_dnf:
                # For DNF, plot starting grid and a dashed connection line to position 20 (DNF)
                finish_val = 20
                line_style = dict(color='#ef4444', width=2, dash='dash')
                finish_text = f"Grid: {grid} | DNF"
                finish_marker = dict(color='#ef4444', size=12, symbol='x')
            else:
                finish_val = finish
                # Gained position (green), Lost position (red)
                if pd.notna(finish_val):
                    line_color = '#2ecc71' if finish_val < grid else '#e74c3c' if finish_val > grid else '#888899'
                else:
                    line_color = '#888899'
                line_style = dict(color=line_color, width=2.5)
                finish_text = f"Finish: {finish_val:.1f}" if is_season else f"Finish: {int(finish_val)}"
                finish_marker = dict(color=color, size=13, symbol='circle', line=dict(color='#FFF', width=1))

            grid_text = f"Grid: {grid:.1f}" if is_season else f"Grid: {int(grid)}"

            # 1. Add connection line
            if pd.notna(grid) and pd.notna(finish_val):
                fig_dumbbell.add_trace(go.Scatter(
                    x=[grid, finish_val],
                    y=[label, label],
                    mode='lines',
                    line=line_style,
                    showlegend=False,
                    hoverinfo='skip'
                ))

            # 2. Add Start dot (Grid Position) - Hollow circle or distinct style
            if pd.notna(grid):
                fig_dumbbell.add_trace(go.Scatter(
                    x=[grid],
                    y=[label],
                    mode='markers',
                    marker=dict(color='#FFFFFF', size=11, symbol='circle', line=dict(color='#ff9500', width=2)),
                    name='Grid Position' if idx == 0 else '',
                    legendgroup='grid',
                    showlegend=(idx == 0),
                    hovertext=f"<b>{label}</b><br>{grid_text}",
                    hoverinfo='text'
                ))

            # 3. Add Finish dot
            if pd.notna(finish_val):
                fig_dumbbell.add_trace(go.Scatter(
                    x=[finish_val],
                    y=[label],
                    mode='markers',
                    marker=finish_marker,
                    name='Finish Position' if idx == 0 and not is_dnf else '',
                    legendgroup='finish',
                    showlegend=(idx == 0 and not is_dnf),
                    hovertext=f"<b>{label}</b><br>{finish_text}",
                    hoverinfo='text'
                ))

        # Dumbbell Styling
        fig_dumbbell.update_layout(
            template='plotly_white',
            title={
                "text": f"Dumbbell DNA Chart - {selected_gp if selected_gp != 'ALL' else 'Season Averages'}",
                "y": 0.95, "x": 0.5, "xanchor": "center", "yanchor": "top",
                "font": {"family": "Rajdhani", "size": 18, "color": "#111827"}
            },
            xaxis=dict(
                title=dict(text="Position (1 is Pole / Winner)", font=dict(family="Inter", size=12, color="#4B5563")),
                range=[20.5, 0.5], # Reverse axis (1 on left, 20 on right)
                tickvals=list(range(1, 21)),
                gridcolor='#E5E7EB',
                zeroline=False,
                tickfont=dict(family="Inter", size=10, color="#4B5563")
            ),
            yaxis=dict(
                gridcolor='#E5E7EB',
                autorange='reversed', # keeps sorted order with winner/best at top
                tickfont=dict(family="Inter", size=10, color="#4B5563")
            ),
            paper_bgcolor='#FFFFFF',
            plot_bgcolor='#F9FAFB',
            font={"color": "#111827", "family": "Inter"},
            margin=dict(l=150, r=30, t=80, b=50),
            legend=dict(
                orientation="h",
                yanchor="bottom",
                y=1.02,
                xanchor="right",
                x=1,
                font=dict(family="Inter", size=11, color="#4B5563")
            )
        )

        # ──────────────────────────────────────────────────────────────────────
        # 2. WATERFALL / POSITION CHANGE CHART RENDER
        # ──────────────────────────────────────────────────────────────────────
        fig_waterfall = go.Figure()

        # We construct custom green/red bars
        # Gained positions (Change > 0) -> Green
        # Lost positions (Change < 0) -> Red
        # Keep y-axis sorted identically to the Dumbbell chart for easy scanning!
        
        # Plotly Go Bar
        colors = ['#2ecc71' if x > 0 else '#e74c3c' if x < 0 else '#888899' for x in df_plot['Change']]
        
        fig_waterfall.add_trace(go.Bar(
            x=df_plot['Change'],
            y=df_plot['Label'],
            orientation='h',
            marker_color=colors,
            text=[f"+{x:.1f}" if x > 0 else f"{x:.1f}" if x < 0 else "0" for x in df_plot['Change']] if is_season else [f"+{int(x)}" if x > 0 else f"{int(x)}" if x < 0 else "0" for x in df_plot['Change']],
            textposition='outside',
            hovertext=[
                f"<b>{row['Label']}</b><br>{'Season Net Change' if is_season else 'Race Positions Gained/Lost'}: <b>{row['Change']:+.1f}</b>"
                for _, row in df_plot.iterrows()
            ],
            hoverinfo='text',
            showlegend=False
        ))

        # Waterfall Styling
        max_val = df_plot['Change'].abs().max() if not df_plot.empty else 5
        x_range = [-max_val - 2, max_val + 2] if max_val > 0 else [-5, 5]

        fig_waterfall.update_layout(
            template='plotly_white',
            title={
                "text": f"{'Cumulative Position Changes' if is_season else 'Net Positions Gained / Lost'}",
                "y": 0.95, "x": 0.5, "xanchor": "center", "yanchor": "top",
                "font": {"family": "Rajdhani", "size": 18, "color": "#111827"}
            },
            xaxis=dict(
                title=dict(text="Positions Gained (+Green) / Lost (-Red)", font=dict(family="Inter", size=12, color="#4B5563")),
                range=x_range,
                gridcolor='#E5E7EB',
                zeroline=True,
                zerolinecolor='#111827',
                zerolinewidth=1,
                tickfont=dict(family="Inter", size=10, color="#4B5563")
            ),
            yaxis=dict(
                gridcolor='#E5E7EB',
                showticklabels=False, # Hide labels since y-axis aligns perfectly side-by-side with Dumbbell!
                autorange='reversed' # Align perfectly with Dumbbell DNA Chart
            ),
            paper_bgcolor='#FFFFFF',
            plot_bgcolor='#F9FAFB',
            font={"color": "#111827", "family": "Inter"},
            margin=dict(l=10, r=40, t=80, b=50),
        )

        return fig_dumbbell, fig_waterfall
