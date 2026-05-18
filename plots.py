import pandas as pd
import plotly.graph_objects as go

def create_track_fig(df_dict1, brakes_dict1, df_dict2, brakes_dict2, show_brakes, overtakes_df, show_overtakes, hover_data, title, d1_name=None, d2_name=None):
    fig = go.Figure()
    
    # Plot Track 1 (Driver 1 - Red)
    if df_dict1:
        df1 = pd.DataFrame(df_dict1)
        fig.add_trace(go.Scatter(
            x=df1['X'], y=df1['Y'], 
            mode='lines', 
            line=dict(color='#FF1801', width=3), 
            name=f'{d1_name} Path' if d1_name else 'Driver 1 Path', 
            hoverinfo='skip'
        ))
        
        if show_brakes and brakes_dict1:
            brakes1 = pd.DataFrame(brakes_dict1)
            fig.add_trace(go.Scatter(
                x=brakes1['X'], y=brakes1['Y'], 
                mode='markers', 
                marker=dict(color='#990000', size=14, symbol='circle', line=dict(color='white', width=1.5)), 
                name=f'{d1_name} Brakes' if d1_name else 'Brakes 1'
            ))

    # Plot Track 2 (Driver 2 - Electric Blue)
    if df_dict2:
        df2 = pd.DataFrame(df_dict2)
        fig.add_trace(go.Scatter(
            x=df2['X'], y=df2['Y'], 
            mode='lines', 
            line=dict(color='#2563EB', width=2, dash='dash'), 
            name=f'{d2_name} Path' if d2_name else 'Driver 2 Path', 
            hoverinfo='skip'
        ))
        
        if show_brakes and brakes_dict2:
            brakes2 = pd.DataFrame(brakes_dict2)
            fig.add_trace(go.Scatter(
                x=brakes2['X'], y=brakes2['Y'], 
                mode='markers', 
                marker=dict(color='#1D4ED8', size=15, symbol='x', line=dict(color='white', width=1.5)), 
                name=f'{d2_name} Brakes' if d2_name else 'Brakes 2'
            ))

    # Plot Overtakes
    if show_overtakes and overtakes_df is not None and not overtakes_df.empty:
        # Separate overtakes by driver
        for driver, color, size, symbol in [(d1_name, '#FF1801', 20, 'star'), (d2_name, '#2563EB', 20, 'star-diamond')]:
            if not driver: continue
            mask = overtakes_df['OvertakingDriverName'].astype(str).str.contains(str(driver), case=False, na=False)
            d_overtakes = overtakes_df[mask]
            if not d_overtakes.empty:
                fig.add_trace(go.Scatter(
                    x=d_overtakes['X'], y=d_overtakes['Y'],
                    mode='markers',
                    marker=dict(color=color, size=size, line=dict(color='white', width=1.5), symbol=symbol),
                    name=f'{driver} Overtakes',
                    text=d_overtakes['OvertakingDriverName'] + " overtakes " + d_overtakes['OvertakenDriverName'],
                    hoverinfo='text'
                ))
        
        # Plot remaining overtakes (not by driver 1 or 2)
        if d1_name and d2_name:
            mask1 = overtakes_df['OvertakingDriverName'].astype(str).str.contains(str(d1_name), case=False, na=False)
            mask2 = overtakes_df['OvertakingDriverName'].astype(str).str.contains(str(d2_name), case=False, na=False)
            other_overtakes = overtakes_df[~(mask1 | mask2)]
        else:
            other_overtakes = overtakes_df
            
        if not other_overtakes.empty:
            fig.add_trace(go.Scatter(
                x=other_overtakes['X'], y=other_overtakes['Y'],
                mode='markers',
                marker=dict(color='#F59E0B', size=12, line=dict(color='white', width=1), symbol='star'),
                name='Other Overtakes',
                text=other_overtakes['OvertakingDriverName'] + " overtakes " + other_overtakes['OvertakenDriverName'],
                hoverinfo='text'
            ))
        
    # Cursor marker
    if hover_data:
        dist = hover_data['points'][0]['x']
        if df_dict1:
            df1 = pd.DataFrame(df_dict1)
            idx1 = (df1['Distance'] - dist).abs().idxmin()
            point1 = df1.iloc[idx1]
            fig.add_trace(go.Scatter(
                x=[point1['X']], y=[point1['Y']], 
                mode='markers', 
                marker=dict(color='#B91C1C', size=15, symbol='diamond', line=dict(color='white', width=1.5)), 
                name=f'{d1_name} Pos' if d1_name else 'Pos 1'
            ))
        if df_dict2:
            df2 = pd.DataFrame(df_dict2)
            idx2 = (df2['Distance'] - dist).abs().idxmin()
            point2 = df2.iloc[idx2]
            fig.add_trace(go.Scatter(
                x=[point2['X']], y=[point2['Y']], 
                mode='markers', 
                marker=dict(color='#1D4ED8', size=15, symbol='diamond', line=dict(color='white', width=1.5)), 
                name=f'{d2_name} Pos' if d2_name else 'Pos 2'
            ))

    fig.update_layout(
        template='plotly_white', 
        title=dict(text=title, font=dict(family="Rajdhani", size=20, color="#111827")), 
        showlegend=True, 
        paper_bgcolor="#FFFFFF",
        plot_bgcolor="#F9FAFB",
        margin=dict(l=0, r=0, b=0, t=40)
    )
    fig.update_xaxes(scaleanchor="y", scaleratio=1, visible=False)
    fig.update_yaxes(visible=False)
    return fig

def create_combined_speed_fig(df_dict1, df_dict2, d1_name, d2_name, title):
    fig = go.Figure()
    if df_dict1:
        df1 = pd.DataFrame(df_dict1)
        fig.add_trace(go.Scatter(
            x=df1['Distance'], y=df1['Speed'], 
            mode='lines', 
            line=dict(color='#FF1801', width=2.5), 
            name=f'{d1_name} Speed' if d1_name else 'Speed 1'
        ))
    if df_dict2:
        df2 = pd.DataFrame(df_dict2)
        fig.add_trace(go.Scatter(
            x=df2['Distance'], y=df2['Speed'], 
            mode='lines', 
            line=dict(color='#2563EB', width=2, dash='dash'), 
            name=f'{d2_name} Speed' if d2_name else 'Speed 2'
        ))
    fig.update_layout(
        template='plotly_white', 
        title=dict(text=title, font=dict(family="Rajdhani", size=18, color="#111827")), 
        showlegend=True, 
        paper_bgcolor="#FFFFFF",
        plot_bgcolor="#F9FAFB",
        margin=dict(l=40, r=40, b=40, t=40), 
        xaxis=dict(
            title=dict(text="Distance (m)", font=dict(family="Inter", size=12, color="#4B5563")),
            gridcolor="#E5E7EB",
            tickfont=dict(family="Inter", size=10, color="#4B5563")
        ), 
        yaxis=dict(
            title=dict(text="Speed (km/h)", font=dict(family="Inter", size=12, color="#4B5563")),
            gridcolor="#E5E7EB",
            tickfont=dict(family="Inter", size=10, color="#4B5563")
        )
    )
    return fig
