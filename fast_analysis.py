"""
fast_analysis.py - High-Performance Analysis Engine
Uses Plotly for instant chart rendering. Optimized for high-traffic SaaS.
"""

import pandas as pd
import numpy as np
import json
import logging
from typing import Optional, Dict, Any, List
from concurrent.futures import ThreadPoolExecutor, as_completed
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
from scipy import stats
from sklearn.ensemble import IsolationForest
from sklearn.preprocessing import StandardScaler

logger = logging.getLogger(__name__)


def convert_to_native(obj):
    """Convert NumPy types to native Python types for JSON serialization."""
    if isinstance(obj, dict):
        return {k: convert_to_native(v) for k, v in obj.items()}
    elif isinstance(obj, list):
        return [convert_to_native(v) for v in obj]
    elif isinstance(obj, (np.integer, np.int64, np.int32)):
        return int(obj)
    elif isinstance(obj, (np.floating, np.float64, np.float32)):
        return float(obj)
    elif isinstance(obj, np.ndarray):
        return obj.tolist()
    elif isinstance(obj, np.bool_):
        return bool(obj)
    else:
        return obj


# =============================================================================
# SMART COLUMN DETECTION
# =============================================================================

def detect_column_types(df: pd.DataFrame) -> Dict[str, List[str]]:
    """Intelligently categorize columns by type."""
    result = {
        "numeric": [],
        "categorical": [],
        "datetime": [],
        "text": [],
        "id": []
    }
    
    for col in df.columns:
        # Skip if too many missing
        if df[col].isna().mean() > 0.9:
            continue
            
        # Check for datetime
        if pd.api.types.is_datetime64_any_dtype(df[col]):
            result["datetime"].append(col)
            continue
        
        # Try parsing as datetime
        if df[col].dtype == 'object':
            try:
                pd.to_datetime(df[col].dropna().head(20))
                result["datetime"].append(col)
                continue
            except:
                pass
        
        # Check numeric
        if pd.api.types.is_numeric_dtype(df[col]):
            # Check if it's an ID column
            unique_ratio = df[col].nunique() / len(df)
            if unique_ratio > 0.9 and df[col].nunique() > 10:
                result["id"].append(col)
            else:
                result["numeric"].append(col)
            continue
        
        # Check categorical
        if df[col].dtype == 'object' or pd.api.types.is_categorical_dtype(df[col]):
            unique_count = df[col].nunique()
            if unique_count <= 50:
                result["categorical"].append(col)
            else:
                result["text"].append(col)
    
    return result


def auto_detect_time_column(df: pd.DataFrame, col_types: Dict) -> Optional[str]:
    """Auto-detect the best time column for time series analysis."""
    if col_types["datetime"]:
        return col_types["datetime"][0]
    
    # Check column names
    time_keywords = ["date", "time", "timestamp", "created", "updated", "day", "month"]
    for col in df.columns:
        if any(kw in col.lower() for kw in time_keywords):
            try:
                pd.to_datetime(df[col])
                return col
            except:
                pass
    return None


# =============================================================================
# FAST PLOTLY CHARTS (JSON-based, no file I/O)
# =============================================================================

def create_distribution_chart(df: pd.DataFrame, columns: List[str]) -> str:
    """Create distribution charts for numeric columns. Returns Plotly JSON."""
    if not columns:
        return None
    
    cols_to_plot = columns[:6]  # Limit to 6
    n_cols = len(cols_to_plot)
    rows = (n_cols + 1) // 2
    
    fig = make_subplots(
        rows=rows, cols=2,
        subplot_titles=[f"{col}" for col in cols_to_plot]
    )
    
    colors = px.colors.qualitative.Set2
    
    for i, col in enumerate(cols_to_plot):
        row = i // 2 + 1
        col_idx = i % 2 + 1
        
        fig.add_trace(
            go.Histogram(
                x=df[col].dropna(),
                name=col,
                marker_color=colors[i % len(colors)],
                opacity=0.75,
                showlegend=False
            ),
            row=row, col=col_idx
        )
    
    fig.update_layout(
        title="📊 Distribution Analysis",
        height=300 * rows,
        template="plotly_dark",
        paper_bgcolor='rgba(0,0,0,0)',
        plot_bgcolor='rgba(0,0,0,0)',
        font=dict(color='white')
    )
    
    return fig.to_json()


def create_correlation_heatmap(df: pd.DataFrame, numeric_cols: List[str]) -> str:
    """Create correlation heatmap. Returns Plotly JSON."""
    if len(numeric_cols) < 2:
        return None
    
    cols = numeric_cols[:10]  # Limit to 10
    corr = df[cols].corr()
    
    fig = go.Figure(data=go.Heatmap(
        z=corr.values,
        x=corr.columns,
        y=corr.columns,
        colorscale='RdBu_r',
        zmid=0,
        text=np.round(corr.values, 2),
        texttemplate='%{text}',
        textfont={"size": 10},
        hoverongaps=False
    ))
    
    fig.update_layout(
        title="🔗 Correlation Matrix",
        height=500,
        template="plotly_dark",
        paper_bgcolor='rgba(0,0,0,0)',
        plot_bgcolor='rgba(0,0,0,0)',
        font=dict(color='white')
    )
    
    return fig.to_json()


def create_time_series_chart(df: pd.DataFrame, time_col: str, value_cols: List[str]) -> str:
    """Create time series line chart. Returns Plotly JSON."""
    if not time_col or not value_cols:
        return None
    
    df_sorted = df.sort_values(time_col)
    cols = value_cols[:4]  # Limit to 4 series
    
    fig = go.Figure()
    colors = px.colors.qualitative.Plotly
    
    for i, col in enumerate(cols):
        fig.add_trace(go.Scatter(
            x=df_sorted[time_col],
            y=df_sorted[col],
            mode='lines+markers',
            name=col,
            line=dict(color=colors[i % len(colors)], width=2),
            marker=dict(size=4)
        ))
    
    fig.update_layout(
        title="📈 Time Series Trends",
        xaxis_title=time_col,
        yaxis_title="Value",
        height=400,
        template="plotly_dark",
        paper_bgcolor='rgba(0,0,0,0)',
        plot_bgcolor='rgba(0,0,0,0)',
        font=dict(color='white'),
        legend=dict(orientation="h", yanchor="bottom", y=1.02)
    )
    
    return fig.to_json()


def create_category_chart(df: pd.DataFrame, cat_cols: List[str], num_cols: List[str]) -> str:
    """Create category breakdown charts. Returns Plotly JSON."""
    if not cat_cols:
        return None
    
    cat_col = cat_cols[0]
    value_counts = df[cat_col].value_counts().head(10)
    
    fig = go.Figure(data=[
        go.Bar(
            x=value_counts.index.astype(str),
            y=value_counts.values,
            marker_color=px.colors.qualitative.Set2,
            text=value_counts.values,
            textposition='auto'
        )
    ])
    
    fig.update_layout(
        title=f"📊 {cat_col} Distribution",
        xaxis_title=cat_col,
        yaxis_title="Count",
        height=400,
        template="plotly_dark",
        paper_bgcolor='rgba(0,0,0,0)',
        plot_bgcolor='rgba(0,0,0,0)',
        font=dict(color='white')
    )
    
    return fig.to_json()


def create_anomaly_chart(df: pd.DataFrame, numeric_cols: List[str], anomaly_mask: np.ndarray) -> str:
    """Create anomaly visualization. Returns Plotly JSON."""
    if len(numeric_cols) < 2:
        return None
    
    col1, col2 = numeric_cols[0], numeric_cols[1]
    
    fig = go.Figure()
    
    # Normal points
    normal_mask = ~anomaly_mask
    fig.add_trace(go.Scatter(
        x=df.loc[normal_mask, col1],
        y=df.loc[normal_mask, col2],
        mode='markers',
        name='Normal',
        marker=dict(color='#4CAF50', size=8, opacity=0.6)
    ))
    
    # Anomaly points
    fig.add_trace(go.Scatter(
        x=df.loc[anomaly_mask, col1],
        y=df.loc[anomaly_mask, col2],
        mode='markers',
        name=f'Anomalies ({anomaly_mask.sum()})',
        marker=dict(color='#F44336', size=12, symbol='x', line=dict(width=2))
    ))
    
    fig.update_layout(
        title="🚨 Anomaly Detection",
        xaxis_title=col1,
        yaxis_title=col2,
        height=400,
        template="plotly_dark",
        paper_bgcolor='rgba(0,0,0,0)',
        plot_bgcolor='rgba(0,0,0,0)',
        font=dict(color='white')
    )
    
    return fig.to_json()


# =============================================================================
# EXECUTIVE-LEVEL PRO CHARTS
# =============================================================================

def create_kpi_gauges(df: pd.DataFrame, numeric_cols: List[str], stats: Dict) -> str:
    """Create KPI gauge charts for key metrics - CEO favorite!"""
    if not numeric_cols or not stats:
        return None
    
    cols = [c for c in numeric_cols[:4] if c in stats]
    if not cols:
        return None
    
    n = len(cols)
    fig = make_subplots(
        rows=1, cols=n,
        specs=[[{"type": "indicator"}] * n],
        subplot_titles=cols
    )
    
    colors = ["#6366f1", "#22c55e", "#f59e0b", "#ef4444"]
    
    for i, col in enumerate(cols):
        s = stats[col]
        current = s.get("mean", 0)
        max_val = s.get("max", current * 1.5)
        
        fig.add_trace(go.Indicator(
            mode="gauge+number+delta",
            value=current,
            delta={'reference': s.get("median", current), 'relative': True, 'valueformat': '.1%'},
            gauge={
                'axis': {'range': [0, max_val], 'tickcolor': 'white'},
                'bar': {'color': colors[i % len(colors)]},
                'bgcolor': 'rgba(255,255,255,0.1)',
                'borderwidth': 2,
                'bordercolor': 'rgba(255,255,255,0.3)',
                'steps': [
                    {'range': [0, max_val * 0.5], 'color': 'rgba(255,255,255,0.05)'},
                    {'range': [max_val * 0.5, max_val * 0.75], 'color': 'rgba(255,255,255,0.1)'},
                ],
                'threshold': {
                    'line': {'color': '#22c55e', 'width': 4},
                    'thickness': 0.75,
                    'value': s.get("q75", max_val * 0.75)
                }
            },
            title={'text': col, 'font': {'size': 14, 'color': 'white'}}
        ), row=1, col=i+1)
    
    fig.update_layout(
        title="📊 Executive KPI Dashboard",
        height=350,
        template="plotly_dark",
        paper_bgcolor='rgba(0,0,0,0)',
        font=dict(color='white')
    )
    
    return fig.to_json()


def create_box_plots(df: pd.DataFrame, numeric_cols: List[str]) -> str:
    """Create beautiful box plots showing distribution. Great for executives."""
    if not numeric_cols:
        return None
    
    cols = numeric_cols[:6]
    
    fig = go.Figure()
    colors = px.colors.qualitative.Set2
    
    for i, col in enumerate(cols):
        fig.add_trace(go.Box(
            y=df[col].dropna(),
            name=col,
            marker_color=colors[i % len(colors)],
            boxmean='sd',
            boxpoints='outliers'
        ))
    
    fig.update_layout(
        title="📦 Distribution Box Plots (Mean & Std Dev)",
        yaxis_title="Value",
        height=450,
        template="plotly_dark",
        paper_bgcolor='rgba(0,0,0,0)',
        plot_bgcolor='rgba(0,0,0,0)',
        font=dict(color='white'),
        showlegend=False
    )
    
    return fig.to_json()


def create_scatter_matrix(df: pd.DataFrame, numeric_cols: List[str]) -> str:
    """Create scatter matrix for correlation visualization."""
    if len(numeric_cols) < 2:
        return None
    
    cols = numeric_cols[:4]  # Limit to 4 for readability
    
    fig = px.scatter_matrix(
        df[cols],
        dimensions=cols,
        color_discrete_sequence=['#6366f1'],
        opacity=0.6
    )
    
    fig.update_traces(diagonal_visible=True, showupperhalf=False)
    fig.update_layout(
        title="🔍 Scatter Matrix - Variable Relationships",
        height=600,
        template="plotly_dark",
        paper_bgcolor='rgba(0,0,0,0)',
        plot_bgcolor='rgba(0,0,0,0)',
        font=dict(color='white', size=10)
    )
    
    return fig.to_json()


def create_pie_chart(df: pd.DataFrame, cat_cols: List[str]) -> str:
    """Create pie chart for categorical breakdown."""
    if not cat_cols:
        return None
    
    col = cat_cols[0]
    value_counts = df[col].value_counts().head(8)
    
    fig = go.Figure(data=[go.Pie(
        labels=value_counts.index.astype(str),
        values=value_counts.values,
        hole=0.4,
        marker=dict(colors=px.colors.qualitative.Set3),
        textinfo='label+percent',
        textposition='outside',
        pull=[0.05 if i == 0 else 0 for i in range(len(value_counts))]
    )])
    
    fig.update_layout(
        title=f"🥧 {col} Breakdown",
        height=400,
        template="plotly_dark",
        paper_bgcolor='rgba(0,0,0,0)',
        font=dict(color='white'),
        showlegend=True,
        legend=dict(orientation="h", yanchor="bottom", y=-0.2)
    )
    
    return fig.to_json()


def create_treemap(df: pd.DataFrame, cat_cols: List[str], num_cols: List[str]) -> str:
    """Create treemap visualization - impressive for executives!"""
    if not cat_cols or not num_cols:
        return None
    
    cat_col = cat_cols[0]
    num_col = num_cols[0]
    
    agg = df.groupby(cat_col)[num_col].sum().reset_index()
    agg = agg.nlargest(10, num_col)
    
    fig = px.treemap(
        agg,
        path=[cat_col],
        values=num_col,
        color=num_col,
        color_continuous_scale='Blues'
    )
    
    fig.update_layout(
        title=f"🌳 {num_col} by {cat_col} (Treemap)",
        height=450,
        template="plotly_dark",
        paper_bgcolor='rgba(0,0,0,0)',
        font=dict(color='white')
    )
    
    return fig.to_json()


def create_violin_plots(df: pd.DataFrame, numeric_cols: List[str]) -> str:
    """Create violin plots showing full distribution shape."""
    if not numeric_cols:
        return None
    
    cols = numeric_cols[:4]
    
    fig = go.Figure()
    colors = px.colors.qualitative.Pastel
    
    for i, col in enumerate(cols):
        fig.add_trace(go.Violin(
            y=df[col].dropna(),
            name=col,
            box_visible=True,
            meanline_visible=True,
            fillcolor=colors[i % len(colors)],
            line_color='white',
            opacity=0.7
        ))
    
    fig.update_layout(
        title="🎻 Violin Plots - Full Distribution Shape",
        yaxis_title="Value",
        height=450,
        template="plotly_dark",
        paper_bgcolor='rgba(0,0,0,0)',
        plot_bgcolor='rgba(0,0,0,0)',
        font=dict(color='white')
    )
    
    return fig.to_json()


def create_radar_chart(df: pd.DataFrame, numeric_cols: List[str], stats: Dict) -> str:
    """Create radar/spider chart for multi-dimensional comparison."""
    if len(numeric_cols) < 3:
        return None
    
    cols = [c for c in numeric_cols[:6] if c in stats]
    if len(cols) < 3:
        return None
    
    # Normalize values to 0-100 scale
    values = []
    for col in cols:
        s = stats[col]
        min_val = s.get("min", 0)
        max_val = s.get("max", 1)
        mean_val = s.get("mean", 0)
        if max_val > min_val:
            normalized = (mean_val - min_val) / (max_val - min_val) * 100
        else:
            normalized = 50
        values.append(normalized)
    
    values.append(values[0])  # Close the polygon
    cols_closed = cols + [cols[0]]
    
    fig = go.Figure()
    
    fig.add_trace(go.Scatterpolar(
        r=values,
        theta=cols_closed,
        fill='toself',
        fillcolor='rgba(99, 102, 241, 0.3)',
        line=dict(color='#6366f1', width=2),
        name='Current'
    ))
    
    fig.update_layout(
        title="🕸️ Multi-Metric Radar Analysis",
        height=450,
        template="plotly_dark",
        paper_bgcolor='rgba(0,0,0,0)',
        font=dict(color='white'),
        polar=dict(
            radialaxis=dict(visible=True, range=[0, 100], gridcolor='rgba(255,255,255,0.1)'),
            angularaxis=dict(gridcolor='rgba(255,255,255,0.1)')
        )
    )
    
    return fig.to_json()


def create_waterfall_chart(df: pd.DataFrame, numeric_cols: List[str]) -> str:
    """Create waterfall chart showing cumulative effect."""
    if not numeric_cols:
        return None
    
    col = numeric_cols[0]
    
    # Calculate changes between consecutive values
    data = df[col].dropna().head(15)
    if len(data) < 3:
        return None
    
    changes = data.diff().fillna(data.iloc[0])
    
    fig = go.Figure(go.Waterfall(
        name="",
        orientation="v",
        x=[f"Step {i+1}" for i in range(len(changes))],
        y=changes.values,
        connector={"line": {"color": "rgba(99, 102, 241, 0.5)"}},
        increasing={"marker": {"color": "#22c55e"}},
        decreasing={"marker": {"color": "#ef4444"}},
        totals={"marker": {"color": "#6366f1"}}
    ))
    
    fig.update_layout(
        title=f"📊 {col} Waterfall Analysis",
        height=400,
        template="plotly_dark",
        paper_bgcolor='rgba(0,0,0,0)',
        plot_bgcolor='rgba(0,0,0,0)',
        font=dict(color='white'),
        showlegend=False
    )
    
    return fig.to_json()


def create_area_chart(df: pd.DataFrame, time_col: str, numeric_cols: List[str]) -> str:
    """Create stacked area chart for time series."""
    if not time_col or not numeric_cols:
        return None
    
    df_sorted = df.sort_values(time_col)
    cols = numeric_cols[:3]
    
    fig = go.Figure()
    colors = ['#6366f1', '#22c55e', '#f59e0b']
    
    for i, col in enumerate(cols):
        fig.add_trace(go.Scatter(
            x=df_sorted[time_col],
            y=df_sorted[col],
            mode='lines',
            name=col,
            stackgroup='one',
            fillcolor=colors[i % len(colors)],
            line=dict(width=0.5, color='white')
        ))
    
    fig.update_layout(
        title="📈 Stacked Area Chart - Cumulative Trends",
        height=400,
        template="plotly_dark",
        paper_bgcolor='rgba(0,0,0,0)',
        plot_bgcolor='rgba(0,0,0,0)',
        font=dict(color='white'),
        legend=dict(orientation="h", yanchor="bottom", y=1.02)
    )
    
    return fig.to_json()


# =============================================================================
# ADVANCED STATISTICS
# =============================================================================

def compute_advanced_stats(df: pd.DataFrame, numeric_cols: List[str]) -> Dict[str, Any]:
    """Compute advanced statistics for numeric columns."""
    stats_results = {}
    
    for col in numeric_cols[:10]:
        data = df[col].dropna()
        if len(data) < 10:
            continue
        
        # Basic stats
        basic = {
            "mean": round(data.mean(), 2),
            "median": round(data.median(), 2),
            "std": round(data.std(), 2),
            "min": round(data.min(), 2),
            "max": round(data.max(), 2),
            "q25": round(data.quantile(0.25), 2),
            "q75": round(data.quantile(0.75), 2),
        }
        
        # Normality test
        if len(data) >= 20:
            try:
                _, p_value = stats.shapiro(data.sample(min(1000, len(data))))
                basic["is_normal"] = p_value > 0.05
                basic["normality_p"] = round(p_value, 4)
            except:
                basic["is_normal"] = None
        
        # Skewness and kurtosis
        basic["skewness"] = round(data.skew(), 3)
        basic["kurtosis"] = round(data.kurtosis(), 3)
        
        # Missing data
        basic["missing_pct"] = round(df[col].isna().mean() * 100, 1)
        basic["zeros_pct"] = round((df[col] == 0).mean() * 100, 1)
        
        stats_results[col] = basic
    
    return stats_results


def detect_anomalies_fast(df: pd.DataFrame, numeric_cols: List[str]) -> Dict[str, Any]:
    """Fast anomaly detection using Isolation Forest."""
    if len(numeric_cols) < 1:
        return {"count": 0, "indices": [], "mask": []}
    
    cols = numeric_cols[:10]
    X = df[cols].fillna(df[cols].median())
    
    # Standardize
    scaler = StandardScaler()
    X_scaled = scaler.fit_transform(X)
    
    # Isolation Forest
    iso = IsolationForest(contamination=0.02, random_state=42, n_jobs=-1)
    predictions = iso.fit_predict(X_scaled)
    
    anomaly_mask = predictions == -1
    
    return {
        "count": int(anomaly_mask.sum()),
        "percentage": round(anomaly_mask.mean() * 100, 2),
        "indices": np.where(anomaly_mask)[0].tolist()[:50],
        "mask": anomaly_mask
    }


def get_top_correlations(df: pd.DataFrame, numeric_cols: List[str], top_n: int = 5) -> List[Dict]:
    """Get top correlated pairs."""
    if len(numeric_cols) < 2:
        return []
    
    cols = numeric_cols[:15]
    corr = df[cols].corr()
    
    # Get upper triangle
    pairs = []
    for i, c1 in enumerate(cols):
        for j, c2 in enumerate(cols):
            if i < j:
                val = corr.loc[c1, c2]
                if not np.isnan(val):
                    pairs.append({
                        "col1": c1,
                        "col2": c2,
                        "correlation": round(val, 3),
                        "strength": "strong" if abs(val) > 0.7 else "moderate" if abs(val) > 0.4 else "weak"
                    })
    
    # Sort by absolute value
    pairs.sort(key=lambda x: abs(x["correlation"]), reverse=True)
    return pairs[:top_n]


# =============================================================================
# INSIGHT GENERATOR
# =============================================================================

def generate_smart_insights(
    df: pd.DataFrame,
    col_types: Dict,
    stats: Dict,
    anomalies: Dict,
    correlations: List
) -> List[Dict]:
    """Generate intelligent insights like a data scientist."""
    insights = []
    
    # Data quality insight
    total_missing = df.isna().sum().sum()
    total_cells = df.size
    missing_pct = total_missing / total_cells * 100
    
    if missing_pct < 1:
        insights.append({
            "type": "quality",
            "icon": "✅",
            "title": "Excellent Data Quality",
            "text": f"Only {missing_pct:.1f}% missing values. Your data is clean and ready for analysis.",
            "priority": 1
        })
    elif missing_pct > 10:
        insights.append({
            "type": "warning",
            "icon": "⚠️",
            "title": "Data Quality Alert",
            "text": f"{missing_pct:.1f}% missing values detected. Consider data cleaning before deep analysis.",
            "priority": 0
        })
    
    # Anomaly insight
    if anomalies["count"] > 0:
        insights.append({
            "type": "anomaly",
            "icon": "🚨",
            "title": f"{anomalies['count']} Anomalies Detected",
            "text": f"Found {anomalies['percentage']}% unusual data points that may indicate errors or special events.",
            "priority": 0
        })
    
    # Correlation insights
    for corr in correlations[:2]:
        if corr["strength"] == "strong":
            direction = "increases" if corr["correlation"] > 0 else "decreases"
            insights.append({
                "type": "correlation",
                "icon": "🔗",
                "title": f"Strong Relationship Found",
                "text": f"{corr['col1']} and {corr['col2']} are strongly correlated (r={corr['correlation']}). When one {direction}, so does the other.",
                "priority": 1
            })
    
    # Top performer insight (for numeric cols)
    for col, s in list(stats.items())[:3]:
        if s.get("skewness", 0) > 1:
            insights.append({
                "type": "distribution",
                "icon": "📊",
                "title": f"{col} is Right-Skewed",
                "text": f"Most values cluster at lower end with some high outliers. Median ({s['median']}) is more representative than mean ({s['mean']}).",
                "priority": 2
            })
            break
        elif s.get("skewness", 0) < -1:
            insights.append({
                "type": "distribution",
                "icon": "📊",
                "title": f"{col} is Left-Skewed",
                "text": f"Most values cluster at higher end. Consider investigating the lower outliers.",
                "priority": 2
            })
            break
    
    # Dataset size insight
    n_rows, n_cols = df.shape
    insights.append({
        "type": "overview",
        "icon": "📋",
        "title": "Dataset Overview",
        "text": f"Analyzing {n_rows:,} rows × {n_cols} columns. {len(col_types['numeric'])} numeric, {len(col_types['categorical'])} categorical columns.",
        "priority": 3
    })
    
    # Sort by priority
    insights.sort(key=lambda x: x["priority"])
    
    return insights


# =============================================================================
# MAIN ANALYSIS FUNCTION
# =============================================================================

def run_fast_analysis(df: pd.DataFrame) -> Dict[str, Any]:
    """
    Run complete fast analysis pipeline.
    Returns all results including Plotly chart JSONs.
    """
    logger.info(f"Starting fast analysis: {df.shape[0]} rows × {df.shape[1]} cols")
    
    results = {
        "overview": {
            "rows": df.shape[0],
            "columns": df.shape[1],
            "memory_mb": round(df.memory_usage(deep=True).sum() / 1024 / 1024, 2)
        },
        "charts": {},
        "stats": {},
        "insights": []
    }
    
    # Detect column types
    col_types = detect_column_types(df)
    results["column_types"] = {k: v for k, v in col_types.items() if v}
    
    # Detect time column
    time_col = auto_detect_time_column(df, col_types)
    if time_col:
        try:
            df[time_col] = pd.to_datetime(df[time_col])
            results["time_column"] = time_col
        except:
            time_col = None
    
    # Compute statistics
    results["stats"] = compute_advanced_stats(df, col_types["numeric"])
    
    # Detect anomalies
    anomalies = detect_anomalies_fast(df, col_types["numeric"])
    results["anomalies"] = {
        "count": anomalies["count"],
        "percentage": anomalies["percentage"],
        "indices": anomalies["indices"]
    }
    
    # Get top correlations
    results["correlations"] = get_top_correlations(df, col_types["numeric"])
    
    # Import premium charts for beautiful visualizations
    try:
        from premium_charts import (
            # Core premium charts
            create_histogram_with_stats, create_premium_correlation, create_premium_timeseries,
            create_premium_kpi_cards, create_premium_box_violin, create_premium_pie,
            create_premium_scatter, create_premium_waterfall, create_premium_radar,
            create_premium_area_stack, create_premium_bar,
            # Personalized insight charts
            create_pareto_chart, create_sunburst_chart, create_bubble_chart, create_funnel_chart,
            create_parallel_coordinates, create_bullet_chart, create_percentile_chart,
            create_top_bottom_chart, create_segment_comparison, create_heatmap_table,
            create_outlier_analysis, create_trend_sparklines
        )
        use_premium = True
    except ImportError as e:
        use_premium = False
        logger.warning(f"premium_charts.py not found or error: {e}")
    
    # Generate charts (parallel) - 22 PREMIUM CHARTS FOR PERSONALIZED INSIGHTS
    with ThreadPoolExecutor(max_workers=12) as executor:
        if use_premium:
            futures = {
                # Core premium charts
                executor.submit(create_histogram_with_stats, df, col_types["numeric"]): "distribution",
                executor.submit(create_premium_correlation, df, col_types["numeric"]): "correlation",
                executor.submit(create_premium_kpi_cards, df, col_types["numeric"], results["stats"]): "kpi_gauges",
                executor.submit(create_premium_box_violin, df, col_types["numeric"]): "box_violin",
                executor.submit(create_premium_pie, df, col_types["categorical"]): "pie_chart",
                executor.submit(create_premium_scatter, df, col_types["numeric"]): "scatter",
                executor.submit(create_premium_waterfall, df, col_types["numeric"]): "waterfall",
                executor.submit(create_premium_radar, df, col_types["numeric"], results["stats"]): "radar",
                executor.submit(create_premium_bar, df, col_types["categorical"], col_types["numeric"]): "bar_chart",
                
                # Personalized insight charts
                executor.submit(create_pareto_chart, df, col_types["categorical"], col_types["numeric"]): "pareto",
                executor.submit(create_sunburst_chart, df, col_types["categorical"], col_types["numeric"]): "sunburst",
                executor.submit(create_bubble_chart, df, col_types["numeric"]): "bubble",
                executor.submit(create_funnel_chart, df, col_types["categorical"], col_types["numeric"]): "funnel",
                executor.submit(create_parallel_coordinates, df, col_types["numeric"], col_types["categorical"]): "parallel",
                executor.submit(create_bullet_chart, df, col_types["numeric"], results["stats"]): "bullet",
                executor.submit(create_percentile_chart, df, col_types["numeric"]): "percentile",
                executor.submit(create_top_bottom_chart, df, col_types["numeric"]): "top_bottom",
                executor.submit(create_segment_comparison, df, col_types["categorical"], col_types["numeric"]): "segment_compare",
                executor.submit(create_heatmap_table, df, col_types["categorical"], col_types["numeric"]): "heatmap_table",
                executor.submit(create_outlier_analysis, df, col_types["numeric"]): "outlier_analysis",
            }
            
            if time_col and col_types["numeric"]:
                futures[executor.submit(create_premium_timeseries, df, time_col, col_types["numeric"])] = "timeseries"
                futures[executor.submit(create_premium_area_stack, df, time_col, col_types["numeric"])] = "area_chart"
                futures[executor.submit(create_trend_sparklines, df, time_col, col_types["numeric"])] = "sparklines"
        else:
            # Fallback to standard charts
            futures = {
                executor.submit(create_distribution_chart, df, col_types["numeric"]): "distribution",
                executor.submit(create_correlation_heatmap, df, col_types["numeric"]): "correlation",
                executor.submit(create_category_chart, df, col_types["categorical"], col_types["numeric"]): "category",
            }
            
            if time_col and col_types["numeric"]:
                futures[executor.submit(create_time_series_chart, df, time_col, col_types["numeric"])] = "timeseries"
        
        if col_types["numeric"] and anomalies["count"] > 0:
            futures[executor.submit(create_anomaly_chart, df, col_types["numeric"], anomalies["mask"])] = "anomaly"
        
        for future in as_completed(futures):
            chart_type = futures[future]
            try:
                chart_json = future.result()
                if chart_json:
                    results["charts"][chart_type] = chart_json
            except Exception as e:
                logger.warning(f"Chart {chart_type} failed: {e}")
    
    # Generate insights
    results["insights"] = generate_smart_insights(
        df, col_types, results["stats"], anomalies, results["correlations"]
    )
    
    logger.info(f"Analysis complete: {len(results['charts'])} charts, {len(results['insights'])} insights")
    
    # Convert all NumPy types to native Python for JSON serialization
    return convert_to_native(results)
