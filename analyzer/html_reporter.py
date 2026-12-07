from pathlib import Path
from html import escape
from collections import Counter
from urllib.parse import urlsplit

from analyzer.models import PerformanceReport


def generate_html_report(
    report: PerformanceReport,
    output_dir: str
) -> None:

    directory = Path(output_dir)
    directory.mkdir(parents=True, exist_ok=True)

    total_requests = sum(
        item.total_requests
        for item in report.load_results
    )

    successful_requests = sum(
        item.successful_requests
        for item in report.load_results
    )

    success_rate = (
        successful_requests / total_requests * 100
        if total_requests > 0 else 0
    )

    severity_counts = Counter(
        issue.severity for issue in report.issues
    )

    http_rows = "".join(
        f"""
        <tr>
            <td>{escape(urlsplit(item.url).path)}</td>
            <td>{item.total_requests}</td>
            <td>{item.average_latency:.2f}</td>
            <td>{item.p50:.2f}</td>
            <td>{item.p95:.2f}</td>
            <td>{item.p99:.2f}</td>
            <td>{item.rps:.2f}</td>
            <td>{item.error_rate:.2f}%</td>
        </tr>
        """
        for item in report.load_results
    )

    python_rows = "".join(
        f"""
        <tr>
            <td>{escape(item.function_name)}</td>
            <td>{item.total_calls}</td>
            <td>{item.min_duration:.2f}</td>
            <td>{item.max_duration:.2f}</td>
            <td>{item.average_duration:.2f}</td>
            <td>{item.p95:.2f}</td>
            <td>{item.failed_calls}</td>
        </tr>
        """
        for item in report.timing_stats
    )

    profiling_rows = "".join(
        f"""
        <tr>
            <td>{escape(item.function_name)}</td>
            <td>{item.total_calls}</td>
            <td>{item.total_time * 1000:.2f}</td>
            <td>{item.cumulative_time * 1000:.2f}</td>
        </tr>
        """
        for item in report.function_profiles
    )

    sql_rows = "".join(
        f"""
        <tr>
            <td>{escape(item.query_name)}</td>
            <td>{item.planning_time:.2f}</td>
            <td>{item.execution_time:.2f}</td>
            <td>{len(item.nodes)}</td>
        </tr>
        """
        for item in report.sql_results
    )

    issues_rows = "".join(
        f"""
        <tr>
            <td>{escape(item.source)}</td>
            <td>{escape(item.target)}</td>
            <td>{escape(item.issue_type)}</td>
            <td>
                <span class="severity {escape(item.severity)}">
                    {escape(item.severity.upper())}
                </span>
            </td>
            <td>{escape(item.description)}</td>
            <td>{escape(item.recommendation)}</td>
        </tr>
        """
        for item in report.issues
    )

    if not issues_rows:
        issues_rows = """
        <tr>
            <td colspan="6">No issues detected</td>
        </tr>
        """

    html = f"""
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport"
          content="width=device-width, initial-scale=1.0">

    <title>Performance Analysis Report</title>

    <style>
        * {{
            box-sizing: border-box;
        }}

        body {{
            margin: 0;
            background: #f5f5f7;
            color: #1d1d1f;
            font-family: -apple-system, BlinkMacSystemFont,
                         "Segoe UI", Arial, sans-serif;
        }}

        .container {{
            max-width: 1440px;
            margin: auto;
            padding: 40px;
        }}

        header {{
            margin-bottom: 32px;
        }}

        h1 {{
            font-size: 36px;
            letter-spacing: -1.5px;
            margin-bottom: 8px;
        }}

        h2 {{
            font-size: 23px;
            margin-top: 0;
            margin-bottom: 24px;
        }}

        .subtitle {{
            color: #86868b;
            line-height: 1.8;
        }}

        .metrics {{
            display: grid;
            grid-template-columns:
                repeat(auto-fit, minmax(180px, 1fr));
            gap: 20px;
            margin-bottom: 24px;
        }}

        .card {{
            background: white;
            border: 1px solid #e8e8ed;
            border-radius: 20px;
            padding: 24px;
            box-shadow: 0 4px 16px rgba(0,0,0,0.03);
            min-width: 0;
        }}

        .metric-label {{
            color: #86868b;
            font-size: 14px;
            margin-bottom: 12px;
        }}

        .metric-value {{
            font-size: 32px;
            font-weight: 700;
        }}

        .blue {{
            color: #3478f6;
        }}

        .green {{
            color: #248a3d;
        }}

        .red {{
            color: #d70015;
        }}

        .section {{
            margin-bottom: 24px;
        }}

        .charts {{
            display: grid;
            grid-template-columns: repeat(2, minmax(0, 1fr));
            gap: 20px;
            margin-bottom: 24px;
        }}

        .charts img {{
            width: 100%;
            height: auto;
            display: block;
        }}

        .table-wrapper {{
            width: 100%;
            overflow-x: auto;
        }}

        table {{
            border-collapse: collapse;
            width: 100%;
            font-size: 13px;
        }}

        th, td {{
            padding: 14px 12px;
            text-align: left;
            border-bottom: 1px solid #eeeeee;
            vertical-align: top;
            overflow-wrap: anywhere;
        }}

        th {{
            color: #6e6e73;
            background: #f5f5f7;
            font-weight: 600;
        }}

        tr:hover td {{
            background: #fafafa;
        }}

        .severity {{
            display: inline-block;
            border-radius: 8px;
            padding: 5px 10px;
            font-size: 12px;
            font-weight: 600;
            white-space: nowrap;
        }}

        .high {{
            background: #ffe5e5;
            color: #d70015;
        }}

        .medium {{
            background: #fff0d6;
            color: #a85d00;
        }}

        .low {{
            background: #e4f7e8;
            color: #248a3d;
        }}

        .issues-table th:nth-child(1),
        .issues-table td:nth-child(1) {{
            min-width: 80px;
            white-space: nowrap;
        }}

        .issues-table th:nth-child(2),
        .issues-table td:nth-child(2) {{
            min-width: 200px;
        }}

        .issues-table th:nth-child(3),
        .issues-table td:nth-child(3) {{
            min-width: 170px;
        }}

        .issues-table th:nth-child(4),
        .issues-table td:nth-child(4) {{
            min-width: 100px;
            white-space: nowrap;
        }}

        .issues-table th:nth-child(5),
        .issues-table td:nth-child(5) {{
            min-width: 250px;
        }}

        .issues-table th:nth-child(6),
        .issues-table td:nth-child(6) {{
            min-width: 250px;
        }}

        footer {{
            text-align: center;
            color: #86868b;
            font-size: 13px;
            padding: 24px;
        }}

        @media (max-width: 900px) {{
            .charts {{
                grid-template-columns: 1fr;
            }}

            .container {{
                padding: 20px;
            }}

            h1 {{
                font-size: 28px;
            }}
        }}
    </style>
</head>

<body>
<div class="container">

    <header>
        <h1>Performance Analysis Report</h1>

        <div class="subtitle">
            Target: {escape(report.base_url)}<br>
            Generated: {escape(report.created_at)}<br>
            Requests per endpoint:
                {report.requests_per_endpoint}<br>
            Concurrency: {report.concurrency}<br>
            Python iterations: {report.iterations}
        </div>
    </header>

    <div class="metrics">

        <div class="card">
            <div class="metric-label">HTTP Requests</div>
            <div class="metric-value blue">
                {total_requests}
            </div>
        </div>

        <div class="card">
            <div class="metric-label">Success Rate</div>
            <div class="metric-value green">
                {success_rate:.2f}%
            </div>
        </div>

        <div class="card">
            <div class="metric-label">SQL Queries</div>
            <div class="metric-value">
                {len(report.sql_results)}
            </div>
        </div>

        <div class="card">
            <div class="metric-label">Total Issues</div>
            <div class="metric-value">
                {len(report.issues)}
            </div>
        </div>

        <div class="card">
            <div class="metric-label">High Severity</div>
            <div class="metric-value red">
                {severity_counts["high"]}
            </div>
        </div>

    </div>

    <div class="charts">
        <div class="card">
            <img src="charts/http_latency.png"
                 alt="HTTP latency">
        </div>

        <div class="card">
            <img src="charts/http_rps.png"
                 alt="HTTP throughput">
        </div>

        <div class="card">
            <img src="charts/python_timing.png"
                 alt="Python execution time">
        </div>

        <div class="card">
            <img src="charts/sql_execution.png"
                 alt="SQL execution time">
        </div>

        <div class="card">
            <img src="charts/issues_severity.png"
                 alt="Issues by severity">
        </div>

        <div class="card">
            <img src="charts/issues_source.png"
                 alt="Issues by source">
        </div>
    </div>

    <section class="card section">
        <h2>HTTP Performance</h2>

        <div class="table-wrapper">
            <table>
                <thead>
                    <tr>
                        <th>Endpoint</th>
                        <th>Requests</th>
                        <th>Avg, ms</th>
                        <th>P50, ms</th>
                        <th>P95, ms</th>
                        <th>P99, ms</th>
                        <th>RPS</th>
                        <th>Error Rate</th>
                    </tr>
                </thead>
                <tbody>
                    {http_rows}
                </tbody>
            </table>
        </div>
    </section>

    <section class="card section">
        <h2>Python Timing Analysis</h2>

        <div class="table-wrapper">
            <table>
                <thead>
                    <tr>
                        <th>Function</th>
                        <th>Calls</th>
                        <th>Min, ms</th>
                        <th>Max, ms</th>
                        <th>Avg, ms</th>
                        <th>P95, ms</th>
                        <th>Failed Calls</th>
                    </tr>
                </thead>
                <tbody>
                    {python_rows}
                </tbody>
            </table>
        </div>
    </section>

    <section class="card section">
        <h2>Python Profiling</h2>

        <div class="table-wrapper">
            <table>
                <thead>
                    <tr>
                        <th>Function</th>
                        <th>Calls</th>
                        <th>Total Time, ms</th>
                        <th>Cumulative Time, ms</th>
                    </tr>
                </thead>
                <tbody>
                    {profiling_rows}
                </tbody>
            </table>
        </div>
    </section>

    <section class="card section">
        <h2>SQL Performance</h2>

        <div class="table-wrapper">
            <table>
                <thead>
                    <tr>
                        <th>Query</th>
                        <th>Planning, ms</th>
                        <th>Execution, ms</th>
                        <th>Plan Nodes</th>
                    </tr>
                </thead>
                <tbody>
                    {sql_rows}
                </tbody>
            </table>
        </div>
    </section>

    <section class="card section">
        <h2>Detected Bottlenecks and Recommendations</h2>

        <div class="table-wrapper">
            <table class="issues-table">
                <thead>
                    <tr>
                        <th>Source</th>
                        <th>Target</th>
                        <th>Issue</th>
                        <th>Severity</th>
                        <th>Description</th>
                        <th>Recommendation</th>
                    </tr>
                </thead>
                <tbody>
                    {issues_rows}
                </tbody>
            </table>
        </div>
    </section>

    <footer>
        Automated Web Application Performance Analyzer
        &copy; 2026
    </footer>

</div>
</body>
</html>
"""

    filepath = directory / "report.html"

    filepath.write_text(
        html,
        encoding="utf-8"
    )