"""
webapp_v2.py - High-Performance Web Application
Minimal UI, fast Plotly charts, multiple export formats.
"""

import os
import uuid
import json
import logging
import threading
from datetime import datetime
from flask import Flask, request, jsonify, send_from_directory, Response

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = Flask(__name__)
app.config['MAX_CONTENT_LENGTH'] = 100 * 1024 * 1024  # 100MB
app.config['UPLOAD_FOLDER'] = 'uploads'
app.config['OUTPUT_FOLDER'] = 'outputs'

os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
os.makedirs(app.config['OUTPUT_FOLDER'], exist_ok=True)

# Store analysis jobs
jobs = {}


# =============================================================================
# MINIMAL UI TEMPLATE
# =============================================================================

MINIMAL_UI = """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>AI Data Analyst</title>
    <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap" rel="stylesheet">
    <script src="https://cdn.plot.ly/plotly-2.27.0.min.js"></script>
    <style>
        * { margin: 0; padding: 0; box-sizing: border-box; }
        
        :root {
            --bg: #0a0a0f;
            --surface: #12121a;
            --border: #1e1e2e;
            --primary: #6366f1;
            --success: #22c55e;
            --warning: #f59e0b;
            --error: #ef4444;
            --text: #e2e8f0;
            --muted: #64748b;
        }
        
        body {
            font-family: 'Inter', sans-serif;
            background: var(--bg);
            color: var(--text);
            min-height: 100vh;
        }
        
        .app { max-width: 1200px; margin: 0 auto; padding: 2rem; }
        
        header {
            display: flex;
            align-items: center;
            gap: 1rem;
            margin-bottom: 2rem;
        }
        
        .logo { font-size: 2rem; }
        
        h1 {
            font-size: 1.5rem;
            font-weight: 600;
            background: linear-gradient(135deg, #6366f1, #a855f7);
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
        }
        
        /* Upload Section */
        .upload-section {
            background: var(--surface);
            border: 2px dashed var(--border);
            border-radius: 16px;
            padding: 3rem;
            text-align: center;
            transition: all 0.2s;
            cursor: pointer;
        }
        
        .upload-section:hover, .upload-section.dragover {
            border-color: var(--primary);
            background: rgba(99, 102, 241, 0.05);
        }
        
        .upload-icon { font-size: 3rem; margin-bottom: 1rem; }
        .upload-text { font-weight: 500; margin-bottom: 0.5rem; }
        .upload-hint { color: var(--muted); font-size: 0.875rem; }
        
        .file-types {
            display: flex;
            justify-content: center;
            gap: 0.5rem;
            margin-top: 1rem;
        }
        
        .file-type {
            background: rgba(255,255,255,0.05);
            padding: 0.25rem 0.75rem;
            border-radius: 20px;
            font-size: 0.75rem;
            color: var(--muted);
        }
        
        /* File Preview */
        .file-preview {
            display: none;
            background: var(--surface);
            border-radius: 12px;
            padding: 1rem;
            margin-top: 1rem;
        }
        
        .file-preview.visible { display: flex; align-items: center; gap: 1rem; }
        
        .file-info { flex: 1; }
        .file-name { font-weight: 500; }
        .file-size { color: var(--muted); font-size: 0.875rem; }
        
        .remove-btn {
            background: none;
            border: none;
            color: var(--error);
            cursor: pointer;
            padding: 0.5rem;
        }
        
        /* Analyze Button */
        .analyze-btn {
            display: none;
            width: 100%;
            padding: 1rem;
            margin-top: 1rem;
            background: linear-gradient(135deg, #6366f1, #8b5cf6);
            color: white;
            border: none;
            border-radius: 12px;
            font-size: 1rem;
            font-weight: 600;
            cursor: pointer;
            transition: transform 0.2s, box-shadow 0.2s;
        }
        
        .analyze-btn.visible { display: block; }
        .analyze-btn:hover { transform: translateY(-2px); box-shadow: 0 10px 30px rgba(99, 102, 241, 0.3); }
        .analyze-btn:disabled { opacity: 0.6; cursor: not-allowed; transform: none; }
        
        /* Progress */
        .progress-section {
            display: none;
            margin-top: 2rem;
            text-align: center;
        }
        
        .progress-section.visible { display: block; }
        
        .spinner {
            width: 50px;
            height: 50px;
            border: 3px solid var(--border);
            border-top-color: var(--primary);
            border-radius: 50%;
            animation: spin 1s linear infinite;
            margin: 0 auto 1rem;
        }
        
        @keyframes spin { to { transform: rotate(360deg); } }
        
        .progress-text { font-weight: 500; margin-bottom: 0.5rem; }
        .progress-status { color: var(--muted); font-size: 0.875rem; }
        
        /* Results */
        .results { display: none; margin-top: 2rem; }
        .results.visible { display: block; }
        
        .results-header {
            display: flex;
            justify-content: space-between;
            align-items: center;
            margin-bottom: 1.5rem;
        }
        
        .results-title { font-size: 1.25rem; font-weight: 600; }
        
        .export-btns { display: flex; gap: 0.5rem; }
        
        .export-btn {
            padding: 0.5rem 1rem;
            border-radius: 8px;
            font-size: 0.875rem;
            font-weight: 500;
            cursor: pointer;
            transition: all 0.2s;
            text-decoration: none;
        }
        
        .export-btn.primary {
            background: var(--primary);
            color: white;
            border: none;
        }
        
        .export-btn.secondary {
            background: transparent;
            color: var(--text);
            border: 1px solid var(--border);
        }
        
        .export-btn:hover { transform: translateY(-1px); }
        
        /* Stats Grid */
        .stats-grid {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(150px, 1fr));
            gap: 1rem;
            margin-bottom: 2rem;
        }
        
        .stat-card {
            background: var(--surface);
            border: 1px solid var(--border);
            border-radius: 12px;
            padding: 1rem;
            text-align: center;
        }
        
        .stat-value {
            font-size: 1.5rem;
            font-weight: 700;
            color: var(--primary);
        }
        
        .stat-label {
            font-size: 0.75rem;
            color: var(--muted);
            text-transform: uppercase;
            letter-spacing: 0.05em;
            margin-top: 0.25rem;
        }
        
        /* Insights */
        .insights-section { margin-bottom: 2rem; }
        .section-title { font-weight: 600; margin-bottom: 1rem; }
        
        .insight {
            display: flex;
            gap: 1rem;
            padding: 1rem;
            background: var(--surface);
            border-radius: 10px;
            margin-bottom: 0.75rem;
            border-left: 3px solid var(--primary);
        }
        
        .insight-icon { font-size: 1.25rem; }
        .insight-content { flex: 1; }
        .insight-title { font-weight: 500; margin-bottom: 0.25rem; }
        .insight-text { color: var(--muted); font-size: 0.875rem; }
        
        /* Charts */
        .charts-grid {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(500px, 1fr));
            gap: 1.5rem;
        }
        
        .chart-card {
            background: var(--surface);
            border: 1px solid var(--border);
            border-radius: 12px;
            padding: 1rem;
            overflow: hidden;
        }
        
        .chart-container { width: 100%; height: 400px; }
        
        /* New Analysis Button */
        .new-analysis {
            text-align: center;
            margin-top: 2rem;
            padding-top: 2rem;
            border-top: 1px solid var(--border);
        }
        
        .new-btn {
            padding: 0.75rem 2rem;
            background: transparent;
            color: var(--text);
            border: 1px solid var(--border);
            border-radius: 8px;
            cursor: pointer;
            font-weight: 500;
        }
        
        .new-btn:hover { background: var(--surface); }
        
        @media (max-width: 768px) {
            .app { padding: 1rem; }
            .charts-grid { grid-template-columns: 1fr; }
            .chart-container { height: 300px; }
        }
    </style>
</head>
<body>
    <div class="app">
        <header>
            <span class="logo">📊</span>
            <h1>AI Data Analyst</h1>
        </header>
        
        <div class="upload-section" id="dropZone">
            <div class="upload-icon">📁</div>
            <p class="upload-text">Drop your file here</p>
            <p class="upload-hint">or click to browse</p>
            <div class="file-types">
                <span class="file-type">CSV</span>
                <span class="file-type">Excel</span>
                <span class="file-type">PDF</span>
            </div>
            <input type="file" id="fileInput" accept=".csv,.xlsx,.xls,.pdf" hidden>
        </div>
        
        <div class="file-preview" id="filePreview">
            <span style="font-size:2rem">📄</span>
            <div class="file-info">
                <div class="file-name" id="fileName"></div>
                <div class="file-size" id="fileSize"></div>
            </div>
            <button class="remove-btn" id="removeBtn">✕</button>
        </div>
        
        <button class="analyze-btn" id="analyzeBtn">🚀 Analyze</button>
        
        <div class="progress-section" id="progress">
            <div class="spinner"></div>
            <p class="progress-text">Analyzing your data...</p>
            <p class="progress-status" id="progressStatus">Starting...</p>
        </div>
        
        <div class="results" id="results">
            <div class="results-header">
                <span class="results-title">✨ Analysis Complete</span>
                <div class="export-btns">
                    <a class="export-btn primary" id="downloadHtml" href="#" download>📥 HTML</a>
                    <button class="export-btn secondary" id="downloadJson">📄 JSON</button>
                </div>
            </div>
            
            <div class="stats-grid" id="statsGrid"></div>
            
            <div class="insights-section">
                <h3 class="section-title">💡 Key Insights</h3>
                <div id="insightsList"></div>
            </div>
            
            <div class="charts-grid" id="chartsGrid"></div>
            
            <div class="new-analysis">
                <button class="new-btn" id="newBtn">🔄 New Analysis</button>
            </div>
        </div>
    </div>
    
    <script>
        const dropZone = document.getElementById('dropZone');
        const fileInput = document.getElementById('fileInput');
        const filePreview = document.getElementById('filePreview');
        const analyzeBtn = document.getElementById('analyzeBtn');
        const progress = document.getElementById('progress');
        const results = document.getElementById('results');
        
        let selectedFile = null;
        let analysisData = null;
        
        // File handling
        dropZone.onclick = () => fileInput.click();
        
        dropZone.ondragover = (e) => { e.preventDefault(); dropZone.classList.add('dragover'); };
        dropZone.ondragleave = () => dropZone.classList.remove('dragover');
        dropZone.ondrop = (e) => {
            e.preventDefault();
            dropZone.classList.remove('dragover');
            if (e.dataTransfer.files[0]) handleFile(e.dataTransfer.files[0]);
        };
        
        fileInput.onchange = (e) => { if (e.target.files[0]) handleFile(e.target.files[0]); };
        
        function handleFile(file) {
            selectedFile = file;
            document.getElementById('fileName').textContent = file.name;
            document.getElementById('fileSize').textContent = formatSize(file.size);
            filePreview.classList.add('visible');
            analyzeBtn.classList.add('visible');
            results.classList.remove('visible');
        }
        
        function formatSize(bytes) {
            if (bytes < 1024) return bytes + ' B';
            if (bytes < 1024*1024) return (bytes/1024).toFixed(1) + ' KB';
            return (bytes/1024/1024).toFixed(1) + ' MB';
        }
        
        document.getElementById('removeBtn').onclick = () => {
            selectedFile = null;
            filePreview.classList.remove('visible');
            analyzeBtn.classList.remove('visible');
            fileInput.value = '';
        };
        
        // Analyze
        analyzeBtn.onclick = async () => {
            if (!selectedFile) return;
            
            analyzeBtn.disabled = true;
            progress.classList.add('visible');
            
            const statuses = ['Uploading...', 'Parsing data...', 'Computing statistics...', 'Detecting patterns...', 'Generating charts...'];
            let i = 0;
            const statusInterval = setInterval(() => {
                document.getElementById('progressStatus').textContent = statuses[i++ % statuses.length];
            }, 1500);
            
            try {
                const formData = new FormData();
                formData.append('file', selectedFile);
                
                const res = await fetch('/analyze', { method: 'POST', body: formData });
                analysisData = await res.json();
                
                clearInterval(statusInterval);
                progress.classList.remove('visible');
                analyzeBtn.disabled = false;
                
                if (analysisData.success) {
                    renderResults(analysisData);
                } else {
                    alert('Error: ' + analysisData.error);
                }
            } catch (err) {
                clearInterval(statusInterval);
                progress.classList.remove('visible');
                analyzeBtn.disabled = false;
                alert('Connection error');
            }
        };
        
        function renderResults(data) {
            // Stats
            const stats = data.overview;
            document.getElementById('statsGrid').innerHTML = `
                <div class="stat-card"><div class="stat-value">${stats.rows.toLocaleString()}</div><div class="stat-label">Rows</div></div>
                <div class="stat-card"><div class="stat-value">${stats.columns}</div><div class="stat-label">Columns</div></div>
                <div class="stat-card"><div class="stat-value">${data.anomalies?.count || 0}</div><div class="stat-label">Anomalies</div></div>
                <div class="stat-card"><div class="stat-value">${Object.keys(data.charts || {}).length}</div><div class="stat-label">Charts</div></div>
            `;
            
            // Insights
            const insightsList = document.getElementById('insightsList');
            insightsList.innerHTML = data.insights.map(i => `
                <div class="insight">
                    <span class="insight-icon">${i.icon}</span>
                    <div class="insight-content">
                        <div class="insight-title">${i.title}</div>
                        <div class="insight-text">${i.text}</div>
                    </div>
                </div>
            `).join('');
            
            // Charts
            const chartsGrid = document.getElementById('chartsGrid');
            chartsGrid.innerHTML = '';
            
            for (const [key, chartJson] of Object.entries(data.charts || {})) {
                const chartData = JSON.parse(chartJson);
                const card = document.createElement('div');
                card.className = 'chart-card';
                card.innerHTML = `<div class="chart-container" id="chart-${key}"></div>`;
                chartsGrid.appendChild(card);
                
                Plotly.newPlot(`chart-${key}`, chartData.data, chartData.layout, {responsive: true});
            }
            
            // Download links
            document.getElementById('downloadHtml').href = data.report_url || '#';
            
            results.classList.add('visible');
            results.scrollIntoView({ behavior: 'smooth' });
        }
        
        document.getElementById('downloadJson').onclick = () => {
            if (!analysisData) return;
            const blob = new Blob([JSON.stringify(analysisData, null, 2)], { type: 'application/json' });
            const url = URL.createObjectURL(blob);
            const a = document.createElement('a');
            a.href = url;
            a.download = 'analysis.json';
            a.click();
        };
        
        document.getElementById('newBtn').onclick = () => {
            selectedFile = null;
            analysisData = null;
            filePreview.classList.remove('visible');
            analyzeBtn.classList.remove('visible');
            results.classList.remove('visible');
            fileInput.value = '';
            window.scrollTo({ top: 0, behavior: 'smooth' });
        };
    </script>
</body>
</html>
"""


# =============================================================================
# ROUTES
# =============================================================================

@app.route('/')
def index():
    return MINIMAL_UI


@app.route('/analyze', methods=['POST'])
def analyze():
    """Handle file upload and run fast analysis."""
    from fast_analysis import run_fast_analysis
    from utils import load_table
    import pandas as pd
    
    if 'file' not in request.files:
        return jsonify({'success': False, 'error': 'No file provided'})
    
    file = request.files['file']
    if not file.filename:
        return jsonify({'success': False, 'error': 'No file selected'})
    
    session_id = str(uuid.uuid4())[:8]
    filename = f"{session_id}_{file.filename}"
    filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
    file.save(filepath)
    
    try:
        # Load data
        ext = os.path.splitext(filepath)[1].lower()
        
        if ext == '.pdf':
            try:
                import pdfplumber
                tables = []
                with pdfplumber.open(filepath) as pdf:
                    for page in pdf.pages:
                        for table in page.extract_tables():
                            if table and len(table) > 1:
                                df = pd.DataFrame(table[1:], columns=table[0])
                                tables.append(df)
                if tables:
                    df = pd.concat(tables, ignore_index=True)
                else:
                    return jsonify({'success': False, 'error': 'No tables found in PDF'})
            except ImportError:
                return jsonify({'success': False, 'error': 'PDF support requires pdfplumber'})
        else:
            df = load_table(filepath)
        
        if df is None or df.empty:
            return jsonify({'success': False, 'error': 'Could not read data'})
        
        # Run fast analysis
        results = run_fast_analysis(df)
        results['success'] = True
        results['session_id'] = session_id
        
        # Generate HTML report
        out_dir = os.path.join(app.config['OUTPUT_FOLDER'], session_id)
        os.makedirs(out_dir, exist_ok=True)
        
        report_html = generate_html_report(results)
        report_path = os.path.join(out_dir, 'report.html')
        with open(report_path, 'w', encoding='utf-8') as f:
            f.write(report_html)
        
        results['report_url'] = f'/outputs/{session_id}/report.html'
        
        return jsonify(results)
        
    except Exception as e:
        logger.error(f"Analysis failed: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({'success': False, 'error': str(e)})
    
    finally:
        try:
            os.remove(filepath)
        except:
            pass


def generate_html_report(results):
    """Generate downloadable HTML report with embedded charts."""
    charts_html = ""
    for key, chart_json in results.get('charts', {}).items():
        charts_html += f'''
        <div class="chart-card">
            <div id="chart-{key}"></div>
        </div>
        <script>
            Plotly.newPlot('chart-{key}', {chart_json}.data, {chart_json}.layout, {{responsive: true}});
        </script>
        '''
    
    insights_html = "".join([
        f'<div class="insight"><span>{i["icon"]}</span><strong>{i["title"]}</strong>: {i["text"]}</div>'
        for i in results.get('insights', [])
    ])
    
    stats = results.get('stats', {})
    stats_html = ""
    for col, s in list(stats.items())[:10]:
        stats_html += f'''
        <tr>
            <td>{col}</td>
            <td>{s.get("mean", "-")}</td>
            <td>{s.get("median", "-")}</td>
            <td>{s.get("std", "-")}</td>
            <td>{s.get("min", "-")}</td>
            <td>{s.get("max", "-")}</td>
        </tr>
        '''
    
    return f'''
    <!DOCTYPE html>
    <html>
    <head>
        <title>AI Data Analysis Report</title>
        <script src="https://cdn.plot.ly/plotly-2.27.0.min.js"></script>
        <style>
            body {{ font-family: Inter, sans-serif; background: #0a0a0f; color: #e2e8f0; padding: 2rem; }}
            .container {{ max-width: 1200px; margin: 0 auto; }}
            h1 {{ color: #6366f1; }}
            .insight {{ background: #12121a; padding: 1rem; margin: 0.5rem 0; border-radius: 8px; border-left: 3px solid #6366f1; }}
            .chart-card {{ background: #12121a; padding: 1rem; margin: 1rem 0; border-radius: 12px; }}
            table {{ width: 100%; border-collapse: collapse; background: #12121a; border-radius: 8px; overflow: hidden; }}
            th, td {{ padding: 0.75rem; text-align: left; border-bottom: 1px solid #1e1e2e; }}
            th {{ background: #1e1e2e; color: #6366f1; }}
        </style>
    </head>
    <body>
        <div class="container">
            <h1>📊 AI Data Analysis Report</h1>
            <p>Generated: {datetime.now().strftime("%Y-%m-%d %H:%M")}</p>
            <p><strong>{results.get("overview", {}).get("rows", 0):,}</strong> rows × <strong>{results.get("overview", {}).get("columns", 0)}</strong> columns</p>
            
            <h2>💡 Key Insights</h2>
            {insights_html}
            
            <h2>📈 Statistics</h2>
            <table>
                <tr><th>Column</th><th>Mean</th><th>Median</th><th>Std</th><th>Min</th><th>Max</th></tr>
                {stats_html}
            </table>
            
            <h2>📊 Visualizations</h2>
            {charts_html}
        </div>
    </body>
    </html>
    '''


@app.route('/outputs/<session_id>/<path:filename>')
def serve_output(session_id, filename):
    return send_from_directory(os.path.join(app.config['OUTPUT_FOLDER'], session_id), filename)


if __name__ == '__main__':
    print("""
╔══════════════════════════════════════════════════════════════╗
║   📊  AI DATA ANALYST v2.0 - Fast & Beautiful                ║
║   Open: http://localhost:5000                                ║
╚══════════════════════════════════════════════════════════════╝
    """)
    app.run(host='0.0.0.0', port=5000, debug=True, threaded=True)
