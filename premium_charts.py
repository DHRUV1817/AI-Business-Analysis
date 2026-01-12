"""
premium_charts.py - Beautiful, Fast, Informative Charts
Premium Plotly visualizations designed to impress executives.
"""

import pandas as pd
import numpy as np
import logging
from typing import Optional, Dict, Any, List
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots

logger = logging.getLogger(__name__)

# Premium color palettes
COLORS = {
    "primary": "#6366f1",
    "secondary": "#8b5cf6", 
    "success": "#22c55e",
    "warning": "#f59e0b",
    "danger": "#ef4444",
    "info": "#3b82f6",
    "gradient": ["#6366f1", "#8b5cf6", "#a855f7", "#d946ef"],
    "rainbow": ["#6366f1", "#22c55e", "#f59e0b", "#ef4444", "#3b82f6", "#a855f7"],
    "cool": ["#06b6d4", "#3b82f6", "#6366f1", "#8b5cf6"],
    "warm": ["#f59e0b", "#f97316", "#ef4444", "#dc2626"],
}

# Standard dark layout for all charts
def get_premium_layout(title: str, height: int = 400) -> dict:
    return {
        "title": {
            "text": title,
            "font": {"size": 18, "color": "white", "family": "Inter, sans-serif"},
            "x": 0.02,
            "xanchor": "left"
        },
        "height": height,
        "template": "plotly_dark",
        "paper_bgcolor": "rgba(0,0,0,0)",
        "plot_bgcolor": "rgba(12,12,20,0.6)",
        "font": {"color": "#e2e8f0", "family": "Inter, sans-serif"},
        "margin": {"l": 60, "r": 30, "t": 60, "b": 50},
        "hoverlabel": {
            "bgcolor": "#1e1e2e",
            "bordercolor": "#6366f1",
            "font": {"color": "white", "size": 12}
        }
    }


# =============================================================================
# PREMIUM DISTRIBUTION CHARTS
# =============================================================================

def create_histogram_with_stats(df: pd.DataFrame, numeric_cols: List[str]) -> str:
    """Beautiful histograms with mean/median lines and stats annotations."""
    if not numeric_cols:
        return None
    
    cols = numeric_cols[:4]
    n = len(cols)
    
    fig = make_subplots(
        rows=2, cols=2,
        subplot_titles=[f"<b>{c}</b>" for c in cols],
        vertical_spacing=0.15,
        horizontal_spacing=0.1
    )
    
    for i, col in enumerate(cols):
        row = i // 2 + 1
        col_idx = i % 2 + 1
        data = df[col].dropna()
        
        # Gradient color based on position
        color = COLORS["gradient"][i % len(COLORS["gradient"])]
        
        fig.add_trace(go.Histogram(
            x=data,
            name=col,
            marker=dict(
                color=color,
                line=dict(color="white", width=1),
                opacity=0.8
            ),
            hovertemplate=f"<b>{col}</b><br>Range: %{{x}}<br>Count: %{{y}}<extra></extra>",
            showlegend=False
        ), row=row, col=col_idx)
        
        # Add mean line
        mean_val = data.mean()
        fig.add_vline(
            x=mean_val, row=row, col=col_idx,
            line=dict(color="#22c55e", width=2, dash="dash"),
            annotation_text=f"μ={mean_val:.1f}",
            annotation_font=dict(color="#22c55e", size=10)
        )
    
    fig.update_layout(**get_premium_layout("📊 Data Distribution with Statistics", 500))
    fig.update_xaxes(gridcolor="rgba(255,255,255,0.05)", showgrid=True)
    fig.update_yaxes(gridcolor="rgba(255,255,255,0.05)", showgrid=True)
    
    return fig.to_json()


def create_premium_correlation(df: pd.DataFrame, numeric_cols: List[str]) -> str:
    """Beautiful correlation heatmap with gradient colors."""
    if len(numeric_cols) < 2:
        return None
    
    cols = numeric_cols[:8]
    corr = df[cols].corr()
    
    # Create custom colorscale
    colorscale = [
        [0, "#ef4444"],
        [0.25, "#f97316"], 
        [0.5, "#1e1e2e"],
        [0.75, "#3b82f6"],
        [1, "#22c55e"]
    ]
    
    fig = go.Figure(data=go.Heatmap(
        z=corr.values,
        x=[f"<b>{c}</b>" for c in corr.columns],
        y=[f"<b>{c}</b>" for c in corr.columns],
        colorscale=colorscale,
        zmid=0,
        text=np.round(corr.values, 2),
        texttemplate="<b>%{text}</b>",
        textfont={"size": 11, "color": "white"},
        hovertemplate="<b>%{x}</b> vs <b>%{y}</b><br>Correlation: %{z:.3f}<extra></extra>",
        colorbar=dict(
            title="<b>r</b>",
            titlefont=dict(color="white"),
            tickfont=dict(color="white"),
            thickness=15
        )
    ))
    
    fig.update_layout(**get_premium_layout("🔗 Correlation Matrix", 450))
    
    return fig.to_json()


def create_premium_timeseries(df: pd.DataFrame, time_col: str, numeric_cols: List[str]) -> str:
    """Beautiful time series with area fill and smooth lines."""
    if not time_col or not numeric_cols:
        return None
    
    df_sorted = df.sort_values(time_col)
    cols = numeric_cols[:3]
    
    fig = go.Figure()
    
    for i, col in enumerate(cols):
        color = COLORS["rainbow"][i]
        
        fig.add_trace(go.Scatter(
            x=df_sorted[time_col],
            y=df_sorted[col],
            mode="lines+markers",
            name=f"<b>{col}</b>",
            line=dict(color=color, width=3, shape="spline"),
            marker=dict(size=6, color=color, line=dict(width=1, color="white")),
            fill="tozeroy",
            fillcolor=f"rgba({int(color[1:3], 16)}, {int(color[3:5], 16)}, {int(color[5:7], 16)}, 0.1)",
            hovertemplate=f"<b>{col}</b><br>Date: %{{x}}<br>Value: %{{y:,.0f}}<extra></extra>"
        ))
    
    layout = get_premium_layout("📈 Time Series Trends", 400)
    layout["legend"] = dict(
        orientation="h", yanchor="bottom", y=1.02, xanchor="center", x=0.5,
        font=dict(size=12)
    )
    layout["xaxis"] = dict(
        gridcolor="rgba(255,255,255,0.05)",
        tickformat="%b %d",
        tickfont=dict(color="#94a3b8")
    )
    layout["yaxis"] = dict(
        gridcolor="rgba(255,255,255,0.05)",
        tickformat=",",
        tickfont=dict(color="#94a3b8")
    )
    
    fig.update_layout(**layout)
    return fig.to_json()


def create_premium_kpi_cards(df: pd.DataFrame, numeric_cols: List[str], stats: Dict) -> str:
    """Executive KPI cards with gauges and delta indicators."""
    if not numeric_cols or not stats:
        return None
    
    cols = [c for c in numeric_cols[:4] if c in stats]
    if not cols:
        return None
    
    n = len(cols)
    fig = make_subplots(
        rows=1, cols=n,
        specs=[[{"type": "indicator"}] * n],
        horizontal_spacing=0.05
    )
    
    colors = COLORS["rainbow"]
    
    for i, col in enumerate(cols):
        s = stats[col]
        current = s.get("mean", 0)
        median = s.get("median", current)
        max_val = s.get("max", current * 1.5)
        
        fig.add_trace(go.Indicator(
            mode="gauge+number+delta",
            value=current,
            number={"font": {"size": 28, "color": "white"}, "valueformat": ",.0f"},
            delta={
                "reference": median,
                "relative": True,
                "valueformat": ".1%",
                "increasing": {"color": "#22c55e"},
                "decreasing": {"color": "#ef4444"}
            },
            gauge={
                "axis": {
                    "range": [0, max_val],
                    "tickcolor": "white",
                    "tickfont": {"size": 10, "color": "#94a3b8"}
                },
                "bar": {"color": colors[i % len(colors)], "thickness": 0.7},
                "bgcolor": "rgba(255,255,255,0.05)",
                "borderwidth": 0,
                "steps": [
                    {"range": [0, max_val * 0.33], "color": "rgba(239,68,68,0.2)"},
                    {"range": [max_val * 0.33, max_val * 0.66], "color": "rgba(245,158,11,0.2)"},
                    {"range": [max_val * 0.66, max_val], "color": "rgba(34,197,94,0.2)"}
                ],
                "threshold": {
                    "line": {"color": "white", "width": 3},
                    "thickness": 0.8,
                    "value": s.get("q75", max_val * 0.75)
                }
            },
            title={"text": f"<b>{col}</b>", "font": {"size": 14, "color": "white"}}
        ), row=1, col=i+1)
    
    fig.update_layout(**get_premium_layout("📊 Executive KPI Dashboard", 320))
    return fig.to_json()


def create_premium_box_violin(df: pd.DataFrame, numeric_cols: List[str]) -> str:
    """Combined box and violin plots for distribution insight."""
    if not numeric_cols:
        return None
    
    cols = numeric_cols[:4]
    
    fig = go.Figure()
    
    for i, col in enumerate(cols):
        color = COLORS["gradient"][i % len(COLORS["gradient"])]
        
        fig.add_trace(go.Violin(
            y=df[col].dropna(),
            name=f"<b>{col}</b>",
            box_visible=True,
            meanline_visible=True,
            fillcolor=color,
            line_color="white",
            opacity=0.7,
            points="outliers",
            hovertemplate=f"<b>{col}</b><br>Value: %{{y:,.1f}}<extra></extra>"
        ))
    
    layout = get_premium_layout("🎻 Distribution Analysis (Violin + Box)", 420)
    layout["violingap"] = 0.3
    layout["violinmode"] = "group"
    
    fig.update_layout(**layout)
    fig.update_yaxes(gridcolor="rgba(255,255,255,0.05)")
    
    return fig.to_json()


def create_premium_pie(df: pd.DataFrame, cat_cols: List[str]) -> str:
    """Beautiful donut chart with pull effect and annotations."""
    if not cat_cols:
        return None
    
    col = cat_cols[0]
    vc = df[col].value_counts().head(6)
    
    fig = go.Figure(data=[go.Pie(
        labels=[f"<b>{l}</b>" for l in vc.index.astype(str)],
        values=vc.values,
        hole=0.5,
        marker=dict(
            colors=COLORS["rainbow"][:len(vc)],
            line=dict(color="rgba(255,255,255,0.3)", width=2)
        ),
        textinfo="label+percent",
        textposition="outside",
        textfont=dict(size=11, color="white"),
        pull=[0.05 if i == 0 else 0 for i in range(len(vc))],
        hovertemplate="<b>%{label}</b><br>Count: %{value:,}<br>Share: %{percent}<extra></extra>"
    )])
    
    # Add center annotation
    total = vc.sum()
    fig.add_annotation(
        text=f"<b>Total</b><br>{total:,}",
        x=0.5, y=0.5,
        font=dict(size=16, color="white"),
        showarrow=False
    )
    
    layout = get_premium_layout(f"🥧 {col} Breakdown", 400)
    layout["showlegend"] = False
    
    fig.update_layout(**layout)
    return fig.to_json()


def create_premium_scatter(df: pd.DataFrame, numeric_cols: List[str]) -> str:
    """Beautiful scatter plot with trend line and density."""
    if len(numeric_cols) < 2:
        return None
    
    x_col, y_col = numeric_cols[0], numeric_cols[1]
    
    fig = go.Figure()
    
    # Main scatter
    fig.add_trace(go.Scatter(
        x=df[x_col],
        y=df[y_col],
        mode="markers",
        marker=dict(
            size=10,
            color=COLORS["primary"],
            opacity=0.7,
            line=dict(width=1, color="white")
        ),
        hovertemplate=f"<b>{x_col}</b>: %{{x:,.0f}}<br><b>{y_col}</b>: %{{y:,.0f}}<extra></extra>",
        name="Data Points"
    ))
    
    # Add trendline
    if len(df) > 5:
        z = np.polyfit(df[x_col].dropna(), df[y_col].dropna(), 1)
        p = np.poly1d(z)
        x_line = np.linspace(df[x_col].min(), df[x_col].max(), 50)
        
        fig.add_trace(go.Scatter(
            x=x_line,
            y=p(x_line),
            mode="lines",
            line=dict(color="#22c55e", width=3, dash="dash"),
            name="Trend Line"
        ))
    
    layout = get_premium_layout(f"🔍 {x_col} vs {y_col}", 400)
    layout["xaxis"] = dict(title=f"<b>{x_col}</b>", gridcolor="rgba(255,255,255,0.05)")
    layout["yaxis"] = dict(title=f"<b>{y_col}</b>", gridcolor="rgba(255,255,255,0.05)")
    layout["legend"] = dict(orientation="h", yanchor="bottom", y=1.02)
    
    fig.update_layout(**layout)
    return fig.to_json()


def create_premium_waterfall(df: pd.DataFrame, numeric_cols: List[str]) -> str:
    """Beautiful waterfall showing incremental changes."""
    if not numeric_cols:
        return None
    
    col = numeric_cols[0]
    data = df[col].dropna().head(10)
    if len(data) < 3:
        return None
    
    changes = data.diff().fillna(data.iloc[0])
    labels = [f"Period {i+1}" for i in range(len(changes))]
    
    colors = [COLORS["success"] if v >= 0 else COLORS["danger"] for v in changes.values]
    
    fig = go.Figure(go.Waterfall(
        x=labels,
        y=changes.values,
        text=[f"+{v:,.0f}" if v >= 0 else f"{v:,.0f}" for v in changes.values],
        textposition="outside",
        textfont=dict(color="white", size=11),
        connector=dict(line=dict(color="rgba(99, 102, 241, 0.5)", width=2)),
        increasing=dict(marker=dict(color=COLORS["success"], line=dict(color="white", width=1))),
        decreasing=dict(marker=dict(color=COLORS["danger"], line=dict(color="white", width=1))),
        totals=dict(marker=dict(color=COLORS["primary"]))
    ))
    
    layout = get_premium_layout(f"📊 {col} - Change Analysis", 400)
    layout["xaxis"] = dict(tickfont=dict(color="#94a3b8"))
    layout["yaxis"] = dict(gridcolor="rgba(255,255,255,0.05)", tickformat=",")
    
    fig.update_layout(**layout)
    return fig.to_json()


def create_premium_radar(df: pd.DataFrame, numeric_cols: List[str], stats: Dict) -> str:
    """Beautiful radar chart for multi-metric comparison."""
    if len(numeric_cols) < 3:
        return None
    
    cols = [c for c in numeric_cols[:6] if c in stats]
    if len(cols) < 3:
        return None
    
    # Normalize to 0-100
    values = []
    for col in cols:
        s = stats[col]
        min_v, max_v, mean_v = s.get("min", 0), s.get("max", 1), s.get("mean", 0.5)
        norm = (mean_v - min_v) / (max_v - min_v) * 100 if max_v > min_v else 50
        values.append(norm)
    
    values.append(values[0])
    cols_closed = cols + [cols[0]]
    
    fig = go.Figure()
    
    fig.add_trace(go.Scatterpolar(
        r=values,
        theta=[f"<b>{c}</b>" for c in cols_closed],
        fill="toself",
        fillcolor="rgba(99, 102, 241, 0.3)",
        line=dict(color=COLORS["primary"], width=3),
        marker=dict(size=8, color=COLORS["primary"]),
        hovertemplate="<b>%{theta}</b><br>Score: %{r:.0f}/100<extra></extra>"
    ))
    
    # Add benchmark line at 50%
    fig.add_trace(go.Scatterpolar(
        r=[50] * len(cols_closed),
        theta=[f"<b>{c}</b>" for c in cols_closed],
        mode="lines",
        line=dict(color="rgba(255,255,255,0.3)", width=1, dash="dash"),
        showlegend=False
    ))
    
    layout = get_premium_layout("🕸️ Multi-Metric Radar Analysis", 450)
    layout["polar"] = dict(
        radialaxis=dict(
            visible=True, range=[0, 100],
            gridcolor="rgba(255,255,255,0.1)",
            tickfont=dict(color="#94a3b8")
        ),
        angularaxis=dict(
            gridcolor="rgba(255,255,255,0.1)",
            tickfont=dict(color="white", size=11)
        ),
        bgcolor="rgba(0,0,0,0)"
    )
    
    fig.update_layout(**layout)
    return fig.to_json()


def create_premium_area_stack(df: pd.DataFrame, time_col: str, numeric_cols: List[str]) -> str:
    """Beautiful stacked area chart for cumulative trends."""
    if not time_col or not numeric_cols:
        return None
    
    df_sorted = df.sort_values(time_col)
    cols = numeric_cols[:3]
    
    fig = go.Figure()
    colors = COLORS["gradient"][:len(cols)]
    
    for i, col in enumerate(cols):
        fig.add_trace(go.Scatter(
            x=df_sorted[time_col],
            y=df_sorted[col],
            name=f"<b>{col}</b>",
            mode="lines",
            stackgroup="one",
            fillcolor=colors[i],
            line=dict(width=0.5, color="white"),
            hovertemplate=f"<b>{col}</b><br>Date: %{{x}}<br>Value: %{{y:,.0f}}<extra></extra>"
        ))
    
    layout = get_premium_layout("📈 Stacked Area - Cumulative View", 400)
    layout["legend"] = dict(orientation="h", yanchor="bottom", y=1.02, xanchor="center", x=0.5)
    layout["xaxis"] = dict(tickformat="%b %d", gridcolor="rgba(255,255,255,0.05)")
    layout["yaxis"] = dict(tickformat=",", gridcolor="rgba(255,255,255,0.05)")
    
    fig.update_layout(**layout)
    return fig.to_json()


def create_premium_bar(df: pd.DataFrame, cat_cols: List[str], numeric_cols: List[str]) -> str:
    """Beautiful horizontal bar chart with gradient."""
    if not cat_cols or not numeric_cols:
        return None
    
    cat_col, num_col = cat_cols[0], numeric_cols[0]
    agg = df.groupby(cat_col)[num_col].mean().nlargest(8).sort_values()
    
    fig = go.Figure(go.Bar(
        x=agg.values,
        y=[f"<b>{y}</b>" for y in agg.index.astype(str)],
        orientation="h",
        marker=dict(
            color=agg.values,
            colorscale=[[0, COLORS["primary"]], [1, COLORS["secondary"]]],
            line=dict(color="white", width=1)
        ),
        text=[f"{v:,.0f}" for v in agg.values],
        textposition="outside",
        textfont=dict(color="white", size=11),
        hovertemplate="<b>%{y}</b><br>Avg: %{x:,.1f}<extra></extra>"
    ))
    
    layout = get_premium_layout(f"📊 {num_col} by {cat_col}", 380)
    layout["xaxis"] = dict(gridcolor="rgba(255,255,255,0.05)")
    layout["yaxis"] = dict(automargin=True)
    
    fig.update_layout(**layout)
    return fig.to_json()


# =============================================================================
# PERSONALIZED CUSTOMER INSIGHT CHARTS
# =============================================================================

def create_pareto_chart(df: pd.DataFrame, cat_cols: List[str], numeric_cols: List[str]) -> str:
    """Pareto chart (80/20 rule) - perfect for customer value analysis."""
    if not cat_cols or not numeric_cols:
        return None
    
    cat_col, num_col = cat_cols[0], numeric_cols[0]
    agg = df.groupby(cat_col)[num_col].sum().nlargest(10).sort_values(ascending=False)
    
    # Calculate cumulative percentage
    total = agg.sum()
    cum_pct = (agg.cumsum() / total * 100).values
    
    fig = make_subplots(specs=[[{"secondary_y": True}]])
    
    # Bar chart
    fig.add_trace(go.Bar(
        x=[f"<b>{x}</b>" for x in agg.index.astype(str)],
        y=agg.values,
        marker=dict(
            color=agg.values,
            colorscale=[[0, COLORS["primary"]], [1, COLORS["secondary"]]]
        ),
        name="Value",
        hovertemplate="<b>%{x}</b><br>Value: %{y:,.0f}<extra></extra>"
    ), secondary_y=False)
    
    # Cumulative line
    fig.add_trace(go.Scatter(
        x=[f"<b>{x}</b>" for x in agg.index.astype(str)],
        y=cum_pct,
        mode="lines+markers",
        name="Cumulative %",
        line=dict(color=COLORS["warning"], width=3),
        marker=dict(size=8, color=COLORS["warning"]),
        hovertemplate="Cumulative: %{y:.1f}%<extra></extra>"
    ), secondary_y=True)
    
    # 80% reference line
    fig.add_hline(y=80, line_dash="dash", line_color="#ef4444", 
                  annotation_text="80% threshold", secondary_y=True)
    
    layout = get_premium_layout(f"📊 Pareto Analysis - {num_col}", 420)
    layout["yaxis2"] = dict(title="Cumulative %", range=[0, 105], gridcolor="rgba(0,0,0,0)")
    layout["legend"] = dict(orientation="h", yanchor="bottom", y=1.02)
    
    fig.update_layout(**layout)
    return fig.to_json()


def create_sunburst_chart(df: pd.DataFrame, cat_cols: List[str], numeric_cols: List[str]) -> str:
    """Sunburst chart for hierarchical breakdown - great for org/segment analysis."""
    if len(cat_cols) < 1 or not numeric_cols:
        return None
    
    cat_col, num_col = cat_cols[0], numeric_cols[0]
    
    agg = df.groupby(cat_col)[num_col].sum().reset_index()
    agg = agg.nlargest(8, num_col)
    
    fig = px.sunburst(
        agg,
        path=[cat_col],
        values=num_col,
        color=num_col,
        color_continuous_scale=[[0, COLORS["primary"]], [0.5, COLORS["secondary"]], [1, COLORS["success"]]]
    )
    
    fig.update_traces(
        textinfo="label+percent entry",
        marker=dict(line=dict(color="white", width=2))
    )
    
    layout = get_premium_layout(f"☀️ {cat_col} Sunburst", 450)
    fig.update_layout(**layout)
    return fig.to_json()


def create_bubble_chart(df: pd.DataFrame, numeric_cols: List[str]) -> str:
    """Bubble chart for 3D data visualization - size represents third dimension."""
    if len(numeric_cols) < 3:
        return None
    
    x_col, y_col, size_col = numeric_cols[0], numeric_cols[1], numeric_cols[2]
    
    # Normalize size for better visualization
    size_norm = (df[size_col] - df[size_col].min()) / (df[size_col].max() - df[size_col].min()) * 40 + 10
    
    fig = go.Figure(go.Scatter(
        x=df[x_col],
        y=df[y_col],
        mode="markers",
        marker=dict(
            size=size_norm,
            color=df[size_col],
            colorscale=[[0, COLORS["info"]], [0.5, COLORS["primary"]], [1, COLORS["danger"]]],
            colorbar=dict(title=f"<b>{size_col}</b>", tickfont=dict(color="white")),
            line=dict(width=1, color="white"),
            opacity=0.7
        ),
        hovertemplate=f"<b>{x_col}</b>: %{{x:,.0f}}<br><b>{y_col}</b>: %{{y:,.0f}}<br><b>{size_col}</b>: %{{marker.color:,.0f}}<extra></extra>"
    ))
    
    layout = get_premium_layout(f"🔵 Bubble Analysis: {size_col}", 450)
    layout["xaxis"] = dict(title=f"<b>{x_col}</b>", gridcolor="rgba(255,255,255,0.05)")
    layout["yaxis"] = dict(title=f"<b>{y_col}</b>", gridcolor="rgba(255,255,255,0.05)")
    
    fig.update_layout(**layout)
    return fig.to_json()


def create_funnel_chart(df: pd.DataFrame, cat_cols: List[str], numeric_cols: List[str]) -> str:
    """Funnel chart - perfect for conversion/sales pipeline analysis."""
    if not cat_cols or not numeric_cols:
        return None
    
    cat_col, num_col = cat_cols[0], numeric_cols[0]
    agg = df.groupby(cat_col)[num_col].sum().nlargest(6).sort_values(ascending=False)
    
    fig = go.Figure(go.Funnel(
        y=[f"<b>{y}</b>" for y in agg.index.astype(str)],
        x=agg.values,
        textinfo="value+percent initial",
        textfont=dict(color="white", size=12),
        marker=dict(
            color=COLORS["gradient"][:len(agg)],
            line=dict(color="white", width=2)
        ),
        connector=dict(line=dict(color="rgba(255,255,255,0.3)", width=1)),
        hovertemplate="<b>%{y}</b><br>Value: %{x:,.0f}<br>Conversion: %{percentInitial:.1%}<extra></extra>"
    ))
    
    layout = get_premium_layout(f"🔻 Funnel - {num_col} Flow", 420)
    fig.update_layout(**layout)
    return fig.to_json()


def create_parallel_coordinates(df: pd.DataFrame, numeric_cols: List[str], cat_cols: List[str]) -> str:
    """Parallel coordinates - visualize multi-dimensional customer profiles."""
    if len(numeric_cols) < 3:
        return None
    
    cols = numeric_cols[:5]
    
    # Create dimensions
    dimensions = []
    for col in cols:
        dimensions.append(dict(
            range=[df[col].min(), df[col].max()],
            label=f"<b>{col}</b>",
            values=df[col]
        ))
    
    # Color by first numeric column
    color_col = cols[0]
    
    fig = go.Figure(go.Parcoords(
        line=dict(
            color=df[color_col],
            colorscale=[[0, COLORS["info"]], [0.5, COLORS["primary"]], [1, COLORS["danger"]]],
            showscale=True,
            colorbar=dict(title=f"<b>{color_col}</b>", tickfont=dict(color="white"))
        ),
        dimensions=dimensions,
        labelangle=-30,
        labelfont=dict(size=11, color="white")
    ))
    
    layout = get_premium_layout("🎯 Customer Profile Comparison", 450)
    fig.update_layout(**layout)
    return fig.to_json()


def create_bullet_chart(df: pd.DataFrame, numeric_cols: List[str], stats: Dict) -> str:
    """Bullet charts - compare actual vs target performance."""
    if not numeric_cols or not stats:
        return None
    
    cols = [c for c in numeric_cols[:3] if c in stats]
    if not cols:
        return None
    
    fig = go.Figure()
    
    for i, col in enumerate(cols):
        s = stats[col]
        current = s.get("mean", 0)
        target = s.get("q75", current * 1.1)  # Target = 75th percentile
        max_val = s.get("max", target * 1.2)
        
        # Background ranges
        fig.add_trace(go.Bar(
            x=[max_val], y=[f"<b>{col}</b>"],
            orientation="h",
            marker=dict(color="rgba(255,255,255,0.05)"),
            width=0.5,
            showlegend=False,
            hoverinfo="skip"
        ))
        
        fig.add_trace(go.Bar(
            x=[target], y=[f"<b>{col}</b>"],
            orientation="h",
            marker=dict(color="rgba(255,255,255,0.1)"),
            width=0.5,
            showlegend=False,
            hoverinfo="skip"
        ))
        
        # Actual value bar
        color = COLORS["success"] if current >= target else COLORS["warning"]
        fig.add_trace(go.Bar(
            x=[current], y=[f"<b>{col}</b>"],
            orientation="h",
            marker=dict(color=color),
            width=0.3,
            name=col,
            text=f"{current:,.0f}",
            textposition="outside",
            textfont=dict(color="white"),
            hovertemplate=f"<b>{col}</b><br>Actual: %{{x:,.0f}}<br>Target: {target:,.0f}<extra></extra>"
        ))
    
    layout = get_premium_layout("🎯 Performance vs Target", 350)
    layout["barmode"] = "overlay"
    layout["showlegend"] = False
    fig.update_layout(**layout)
    return fig.to_json()


def create_percentile_chart(df: pd.DataFrame, numeric_cols: List[str]) -> str:
    """Percentile ranking chart - show where each value stands."""
    if not numeric_cols:
        return None
    
    col = numeric_cols[0]
    data = df[col].dropna()
    
    # Calculate percentiles
    percentiles = [10, 25, 50, 75, 90]
    pct_values = [np.percentile(data, p) for p in percentiles]
    
    fig = go.Figure()
    
    # Add percentile bars
    colors = [COLORS["danger"], COLORS["warning"], COLORS["info"], COLORS["success"], COLORS["success"]]
    
    for i, (p, v) in enumerate(zip(percentiles, pct_values)):
        fig.add_trace(go.Bar(
            x=[f"P{p}"],
            y=[v],
            marker=dict(color=colors[i], line=dict(color="white", width=1)),
            text=f"{v:,.0f}",
            textposition="outside",
            textfont=dict(color="white"),
            hovertemplate=f"<b>Percentile {p}</b><br>Value: %{{y:,.0f}}<extra></extra>",
            showlegend=False
        ))
    
    # Add mean line
    mean_val = data.mean()
    fig.add_hline(y=mean_val, line_dash="dash", line_color="#22c55e",
                  annotation_text=f"Mean: {mean_val:,.0f}")
    
    layout = get_premium_layout(f"📊 {col} - Percentile Distribution", 380)
    layout["xaxis"] = dict(title="Percentile", tickfont=dict(color="white"))
    layout["yaxis"] = dict(title=f"<b>{col}</b>", gridcolor="rgba(255,255,255,0.05)")
    
    fig.update_layout(**layout)
    return fig.to_json()


def create_top_bottom_chart(df: pd.DataFrame, numeric_cols: List[str]) -> str:
    """Top 5 vs Bottom 5 analysis - identify best and worst performers."""
    if not numeric_cols:
        return None
    
    col = numeric_cols[0]
    data = df[col].dropna()
    
    # Get top 5 and bottom 5
    top5 = data.nlargest(5).reset_index(drop=True)
    bottom5 = data.nsmallest(5).reset_index(drop=True)
    
    fig = make_subplots(rows=1, cols=2, 
                        subplot_titles=["<b>🏆 Top 5 Performers</b>", "<b>⚠️ Bottom 5 Performers</b>"])
    
    # Top 5
    fig.add_trace(go.Bar(
        x=[f"#{i+1}" for i in range(5)],
        y=top5.values,
        marker=dict(color=COLORS["success"], line=dict(color="white", width=1)),
        text=[f"{v:,.0f}" for v in top5.values],
        textposition="outside",
        textfont=dict(color="white"),
        showlegend=False
    ), row=1, col=1)
    
    # Bottom 5
    fig.add_trace(go.Bar(
        x=[f"#{i+1}" for i in range(5)],
        y=bottom5.values,
        marker=dict(color=COLORS["danger"], line=dict(color="white", width=1)),
        text=[f"{v:,.0f}" for v in bottom5.values],
        textposition="outside",
        textfont=dict(color="white"),
        showlegend=False
    ), row=1, col=2)
    
    layout = get_premium_layout(f"📊 {col} - Top vs Bottom Analysis", 380)
    fig.update_layout(**layout)
    fig.update_yaxes(gridcolor="rgba(255,255,255,0.05)")
    
    return fig.to_json()


def create_segment_comparison(df: pd.DataFrame, cat_cols: List[str], numeric_cols: List[str]) -> str:
    """Segment comparison with grouped bars - compare categories across metrics."""
    if not cat_cols or len(numeric_cols) < 2:
        return None
    
    cat_col = cat_cols[0]
    num_cols = numeric_cols[:3]
    
    categories = df[cat_col].value_counts().head(5).index.tolist()
    
    fig = go.Figure()
    colors = COLORS["rainbow"][:len(num_cols)]
    
    for i, num_col in enumerate(num_cols):
        means = [df[df[cat_col] == cat][num_col].mean() for cat in categories]
        
        fig.add_trace(go.Bar(
            x=[f"<b>{c}</b>" for c in categories],
            y=means,
            name=f"<b>{num_col}</b>",
            marker=dict(color=colors[i], line=dict(color="white", width=1)),
            hovertemplate=f"<b>{num_col}</b><br>%{{x}}: %{{y:,.0f}}<extra></extra>"
        ))
    
    layout = get_premium_layout(f"📊 Segment Comparison by {cat_col}", 420)
    layout["barmode"] = "group"
    layout["legend"] = dict(orientation="h", yanchor="bottom", y=1.02, xanchor="center", x=0.5)
    
    fig.update_layout(**layout)
    fig.update_yaxes(gridcolor="rgba(255,255,255,0.05)")
    
    return fig.to_json()


def create_heatmap_table(df: pd.DataFrame, cat_cols: List[str], numeric_cols: List[str]) -> str:
    """Heatmap table - visualize performance across categories and metrics."""
    if not cat_cols or len(numeric_cols) < 2:
        return None
    
    cat_col = cat_cols[0]
    num_cols = numeric_cols[:4]
    
    categories = df[cat_col].value_counts().head(6).index.tolist()
    
    # Create matrix
    z_values = []
    for cat in categories:
        row = [df[df[cat_col] == cat][col].mean() for col in num_cols]
        z_values.append(row)
    
    # Normalize for color scale
    z_array = np.array(z_values)
    z_norm = (z_array - z_array.min(axis=0)) / (z_array.max(axis=0) - z_array.min(axis=0) + 1e-10)
    
    fig = go.Figure(go.Heatmap(
        z=z_norm,
        x=[f"<b>{c}</b>" for c in num_cols],
        y=[f"<b>{c}</b>" for c in categories],
        text=np.round(z_array, 1),
        texttemplate="%{text:,.0f}",
        textfont=dict(color="white", size=11),
        colorscale=[[0, COLORS["danger"]], [0.5, COLORS["warning"]], [1, COLORS["success"]]],
        showscale=False,
        hovertemplate="<b>%{y}</b> × <b>%{x}</b><br>Value: %{text:,.0f}<extra></extra>"
    ))
    
    layout = get_premium_layout(f"🔥 Performance Heatmap by {cat_col}", 400)
    fig.update_layout(**layout)
    
    return fig.to_json()


def create_outlier_analysis(df: pd.DataFrame, numeric_cols: List[str]) -> str:
    """Outlier analysis - identify unusual data points for personalized review."""
    if not numeric_cols:
        return None
    
    col = numeric_cols[0]
    data = df[col].dropna()
    
    # Calculate IQR
    q1, q3 = np.percentile(data, [25, 75])
    iqr = q3 - q1
    lower = q1 - 1.5 * iqr
    upper = q3 + 1.5 * iqr
    
    normal = data[(data >= lower) & (data <= upper)]
    outliers_low = data[data < lower]
    outliers_high = data[data > upper]
    
    fig = go.Figure()
    
    # Normal distribution
    fig.add_trace(go.Histogram(
        x=normal,
        name="Normal Range",
        marker=dict(color=COLORS["success"], opacity=0.7, line=dict(color="white", width=1)),
        hovertemplate="Normal<br>Range: %{x}<br>Count: %{y}<extra></extra>"
    ))
    
    # Low outliers
    if len(outliers_low) > 0:
        fig.add_trace(go.Histogram(
            x=outliers_low,
            name=f"Low Outliers ({len(outliers_low)})",
            marker=dict(color=COLORS["info"], opacity=0.7, line=dict(color="white", width=1)),
            hovertemplate="Low Outlier<br>Value: %{x}<br>Count: %{y}<extra></extra>"
        ))
    
    # High outliers
    if len(outliers_high) > 0:
        fig.add_trace(go.Histogram(
            x=outliers_high,
            name=f"High Outliers ({len(outliers_high)})",
            marker=dict(color=COLORS["danger"], opacity=0.7, line=dict(color="white", width=1)),
            hovertemplate="High Outlier<br>Value: %{x}<br>Count: %{y}<extra></extra>"
        ))
    
    # Add boundary lines
    fig.add_vline(x=lower, line_dash="dash", line_color=COLORS["info"], annotation_text="Lower Bound")
    fig.add_vline(x=upper, line_dash="dash", line_color=COLORS["danger"], annotation_text="Upper Bound")
    
    layout = get_premium_layout(f"🔍 {col} - Outlier Analysis", 400)
    layout["legend"] = dict(orientation="h", yanchor="bottom", y=1.02)
    layout["barmode"] = "overlay"
    
    fig.update_layout(**layout)
    return fig.to_json()


def create_trend_sparklines(df: pd.DataFrame, time_col: str, numeric_cols: List[str]) -> str:
    """Sparkline grid - quick trend overview for multiple metrics."""
    if not time_col or not numeric_cols:
        return None
    
    cols = numeric_cols[:6]
    n = len(cols)
    rows = (n + 1) // 2
    
    fig = make_subplots(
        rows=rows, cols=2,
        subplot_titles=[f"<b>{c}</b>" for c in cols],
        vertical_spacing=0.12
    )
    
    df_sorted = df.sort_values(time_col)
    
    for i, col in enumerate(cols):
        row = i // 2 + 1
        col_idx = i % 2 + 1
        
        values = df_sorted[col].values
        is_up = values[-1] > values[0] if len(values) > 1 else True
        color = COLORS["success"] if is_up else COLORS["danger"]
        
        fig.add_trace(go.Scatter(
            x=list(range(len(values))),
            y=values,
            mode="lines",
            line=dict(color=color, width=2),
            fill="tozeroy",
            fillcolor=f"rgba({int(color[1:3], 16)}, {int(color[3:5], 16)}, {int(color[5:7], 16)}, 0.2)",
            showlegend=False,
            hovertemplate=f"{col}: %{{y:,.0f}}<extra></extra>"
        ), row=row, col=col_idx)
    
    layout = get_premium_layout("📈 Trend Sparklines - Quick Overview", 350)
    fig.update_layout(**layout)
    fig.update_xaxes(showticklabels=False, showgrid=False)
    fig.update_yaxes(showticklabels=False, showgrid=False)
    
    return fig.to_json()
