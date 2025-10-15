"""
gantt_chart_from_excel.py

Creates a Gantt chart from tasks defined in an Excel file.
This script provides:
  1) Interactive / nice-looking: Plotly Express (exports to HTML)
 

Expected Excel columns (case-insensitive):
  - Task (string)
  - Start (date or datetime)
  - Finish or End (date or datetime)
  - Resource (optional, used for color/group)
  - Percent (optional, 0-100, used to draw progress)

Usage:
  1) Adjust the filename below or pass your own path.
  2) pip install -r requirements.txt
  3) Run: python gantt_chart_from_excel.py

The script will create `gantt.html` (interactive) and `effortt.html`.

"""

import pandas as pd
from datetime import datetime
import os

# --- Try to import optional plotting libraries ---
try:
    import plotly.express as px
    PLOTLY_AVAILABLE = True
except Exception:
    PLOTLY_AVAILABLE = False

import matplotlib.pyplot as plt
import matplotlib.dates as mdates

def plot_gantt_plotly(
    df: pd.DataFrame,
    output_html: str = 'gantt.html',
    main_title: str = 'Project Schedule Overview',
    subtitle: str = 'Progress by Phase',
    show_grid: bool = True,
    grid_color="rgba(150,150,150,0.3)",  # custom color (gray, faint)
    grid_width=1.2,                  # make gridlines slightly thicker
    show_subgrid: bool = True,
    subgrid_color: str = "rgba(220,220,220,0.3)",
    subgrid_width: float = 0.5,
    openhtml: bool = False
    ):
    """Create an interactive Gantt chart with progress bars and percent labels using plotly.express.timeline."""
    if not PLOTLY_AVAILABLE:
        raise RuntimeError('Plotly not available. Install plotly with `pip install plotly`.')    

    fig = px.timeline(
        df,
        x_start='Start',
        x_end='Finish',
        y='Task',
        color='Resource',
        hover_name='Task',
        hover_data={'Start': True, 'Finish': True, 'Percent': True, 'Resource': True},
        color_discrete_sequence=px.colors.qualitative.Set3  # pleasant pastel color palette
    )
    fig.update_yaxes(autorange='reversed')

    fig.update_xaxes(
       dtick="M1",  # monthly major gridlines
        # dtick = 1209600000,  # biweekly minor gridlines (in ms
    )
    

    shapes = []
    annotations = []

    y_categories = list(df['Task'])
    for _, row in df.iterrows():
        percent = float(row.get('Percent', 0) or 0)
        if percent > 0:
            # Compute progress end date
            total = (row['Finish'] - row['Start']).total_seconds()
            done_seconds = total * percent / 100.0
            done_end = row['Start'] + pd.to_timedelta(done_seconds, unit='s')

            # Compute vertical bar position
            y_idx = y_categories.index(row['Task'])
            y0 = y_idx - 0.1
            y1 = y_idx + 0.4

            # Add semi-transparent overlay bar
            shapes.append({
                'type': 'rect',
                'xref': 'x',
                'yref': 'y',
                'x0': row['Start'],
                'x1': done_end,
                'y0': y0,
                'y1': y1,
                'fillcolor': 'rgba(0, 0, 0, 0.25)',
                'opacity': 0.6,
                'layer': 'above',
                'line': {'width': 0}
            })

            # Add percent label in the middle of the completed bar
            midpoint = row['Start'] + pd.to_timedelta(done_seconds / 2, unit='s')
            annotations.append(dict(
                x=midpoint,
                y=row['Task'],
                text=f"{percent:.0f}%",
                showarrow=False,
                font=dict(color="white", size=10, family="Arial Black"),
                align="center",
                xanchor="center",
                yanchor="top"
            ))

    # Apply shapes and annotations
    if shapes:
        print(f'Adding {len(shapes)} progress overlays and {len(annotations)} labels to Gantt chart.')
        fig.update_layout(shapes=shapes, annotations=annotations)

    # ---- Custom style enhancements ----
    # ---- Custom style & gridlines ----
    fig.update_layout(
        title=dict(
            text=f"<b>{main_title}</b><br><span style='font-size:14px;color:gray'>{subtitle}</span>",
            x=0.5, xanchor='center', yanchor='top'
        ),
        xaxis=dict(
            title="📅 Timeline",
            showgrid=show_grid,
            gridcolor=grid_color,
            gridwidth=grid_width,
            zeroline=False,
            tickformat="%b %d, %Y",
            minor=dict(
                showgrid=show_subgrid,
                gridcolor=subgrid_color,
                gridwidth=subgrid_width
            )
        ),
        yaxis=dict(
            title="📋 Tasks",
            showgrid=show_grid,
            gridcolor=grid_color,
            gridwidth=grid_width
        ),
        plot_bgcolor="white",
        paper_bgcolor="white",
        font=dict(family="Arial", size=12, color="#333"),
        legend=dict(
            title="Team / Resource",
            orientation="h",
            yanchor="bottom", y=1.02,
            xanchor="center", x=0.5
        ),
        margin=dict(l=100, r=50, t=120, b=50),
        height=450 + len(df) * 25,
        hovermode='closest'
    )

    fig.write_html(output_html, auto_open=openhtml)
    print(f'✨ Beautiful interactive Gantt exported to {output_html}')
    return fig

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

def plot_team_effort_over_time(df, team_columns, output_html='team_effort.html',
                               title='Project Team Effort Over Time', subtitle='Daily Effort by Team', openhtml=False):
    
    df['Start'] = pd.to_datetime(df['Start'])
    df['Finish'] = pd.to_datetime(df['Finish'])

    # Melt team columns into long format
    df_long = df.melt(id_vars=['Task','Start','Finish'],
                      value_vars=team_columns,
                      var_name='Team',
                      value_name='Percent')
    df_long = df_long[df_long['Percent']>0].copy()

    # Expand tasks into daily slices
    rows = []
    for _, row in df_long.iterrows():
        days = pd.date_range(row['Start'], row['Finish'], freq='D')
        if len(days) > 0:
            daily_percent = row['Percent'] #/ len(days)
            for day in days:
                rows.append({'Date': day, 'Team': row['Team'], 'Effort': daily_percent})

    df_daily = pd.DataFrame(rows)
    df_daily = df_daily.groupby(['Date','Team'], as_index=False)['Effort'].sum()

    # Total effort per day
    total_daily = df_daily.groupby('Date', as_index=False)['Effort'].sum()
    max_daily = df_daily.groupby('Date', as_index=False)['Effort'].max()

    num_members = len(team_columns)
    total_threshold = 100 * num_members

    # Stacked bar chart for individual contributions
    fig = px.bar(df_daily,
                 x='Date',
                 y='Effort',
                 color='Team',
                 color_discrete_sequence=px.colors.qualitative.Set3,
                 labels={'Effort':'% Effort'},
                 hover_data={'Team':True, 'Effort':True})

    fig.update_layout(barmode='stack',
                      xaxis_title='Date',
                      yaxis_title='% Effort',
                      title=f"<b>{title}</b><br><span style='font-size:14px;color:gray'>{subtitle}</span>",
                      plot_bgcolor='white',
                      paper_bgcolor='white',
                      font=dict(family='Arial', size=12, color='#333'),
                      xaxis=dict(showgrid=True, gridcolor='rgba(200,200,200,0.3)',
                                 title_font=dict(family='Arial', size=14, color='#333'),
                                 tickfont=dict(family='Arial', size=12, color='#333')),
                      yaxis=dict(showgrid=True, gridcolor='rgba(200,200,200,0.3)',
                                 title_font=dict(family='Arial', size=14, color='#333'),
                                 tickfont=dict(family='Arial', size=12, color='#333')),
                      legend=dict(title='Team / Member', orientation='h', x=0.5, xanchor='center', y=1.05))

    # Total effort line with conditional markers
    total_marker_color = ['red' if v>total_threshold else 'black' for v in total_daily['Effort']]
    fig.add_trace(go.Scatter(
        x=total_daily['Date'],
        y=total_daily['Effort'],
        mode='lines+markers',
        name='Total Effort',
        line=dict(color='black', width=2),
        marker=dict(color=total_marker_color, size=8, line=dict(width=1, color='black')),
        hovertemplate='Total Effort: %{y:.1f}%<br>Date: %{x|%Y-%m-%d}'
    ))

    # Total threshold line (100% × number of members)
    fig.add_trace(go.Scatter(
        x=total_daily['Date'],
        y=[total_threshold]*len(total_daily),
        mode='lines',
        name='Max Possible Effort',
        line=dict(color='red', width=2, dash='dash'),
        hoverinfo='skip'
    ))

    # Max single-member effort line with conditional markers
    single_marker_color = ['red' if v>100 else 'blue' for v in max_daily['Effort']]
    fig.add_trace(go.Scatter(
        x=max_daily['Date'],
        y=max_daily['Effort'],
        mode='lines+markers',
        name='Max Single Member Effort',
        line=dict(color='blue', width=2),
        marker=dict(color=single_marker_color, size=8, line=dict(width=1, color='black')),
        hovertemplate='Max Single Member: %{y:.1f}%<br>Date: %{x|%Y-%m-%d}'
    ))

    fig.write_html(output_html, auto_open=openhtml)
    print(f'✨ Beautiful team effort chart exported to {output_html}')

    return fig

from plotly.subplots import make_subplots


PLOTLY_AVAILABLE = True

# ----------------- Example / main -----------------
if __name__ == '__main__':

    # Customize chart titles here
    my_header = 'Project Schedule Overview'
    my_subtitle = 'Progress by Team'

    openhtml = False  # Automatically open HTML files after creation

    # Example to create a sample Excel file if not exists
    sample_excel = 'tasks_sample.xlsx'
    if not os.path.exists(sample_excel):
        sample = pd.DataFrame([
            {'Task': 'Project Kickoff', 'Start': '2025-10-01', 'Finish': '2025-10-03', 'Resource': 'Team A', 'Percent': 100, 'Alice':50, 'Bob':50},
            {'Task': 'Design', 'Start': '2025-10-04', 'Finish': '2025-10-15', 'Resource': 'Design', 'Percent': 60, 'Alice':30, 'Charlie':30},
            {'Task': 'Development', 'Start': '2025-10-10', 'Finish': '2025-11-20', 'Resource': 'Dev', 'Percent': 30, 'Bob':500},
            {'Task': 'Testing', 'Start': '2025-11-01', 'Finish': '2025-11-30', 'Resource': 'QA', 'Percent': 0, 'Charlie':0},
            {'Task': 'Deployment', 'Start': '2025-12-01', 'Finish': '2025-12-05', 'Resource': 'Ops', 'Percent': 0, 'Alice':0},
        ])
        sample.to_excel(sample_excel, index=False)
        print(f'Wrote sample Excel to {sample_excel} — edit it or replace with your own file.')

    # Read tasks
    df = pd.read_excel(sample_excel)
    df['Start'] = pd.to_datetime(df['Start'])
    df['Finish'] = pd.to_datetime(df['Finish'])

    # ----------------- Gantt chart -----------------
    gantt_columns = ['Task', 'Start', 'Finish', 'Resource', 'Percent']
    df_gantt = df[gantt_columns]

    fig_gantt =  plot_gantt_plotly(df_gantt, output_html='gantt.html', main_title=my_header, subtitle=my_subtitle, openhtml = openhtml)


    # ----------------- Team effort chart -----------------
    # Select numeric team/player columns
    team_columns = [col for col in df.columns if col not in ['Task','Start','Finish','Resource','Percent']]
    df_effort = df[['Task','Start','Finish'] + team_columns]

    fig_effort= plot_team_effort_over_time(df_effort, team_columns=team_columns, output_html='team_effort.html', title='Team Effort Over Time', openhtml=openhtml)
 

  

    print('Done.')

