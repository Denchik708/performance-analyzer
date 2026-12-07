import json

from pathlib import Path
from dataclasses import asdict, fields
from collections import Counter
from html import escape
from statistics import median
from urllib.parse import urlsplit

import pandas as pd

from analyzer.models import (
    MetricComparison,
    PerformanceReport
)

from analyzer.comparison_visualizer import (
    generate_comparison_charts
)


def generate_comparison_report(
    comparisons: list[MetricComparison],
    before_reports: list[PerformanceReport],
    after_reports: list[PerformanceReport],
    output_dir: str
) -> None:

    directory = Path(output_dir)
    directory.mkdir(parents=True, exist_ok=True)

    data = [
        asdict(item) for item in comparisons
    ]

    with (directory / "comparison.json").open(
        "w",
        encoding="utf-8"
    ) as file:

        json.dump(
            data,
            file,
            indent=4,
            ensure_ascii=False
        )

    pd.DataFrame(
        data,
        columns=[
            field.name
            for field in fields(MetricComparison)
        ]
    ).to_csv(
        directory / "comparison.csv",
        index=False,
        encoding="utf-8-sig"
    )

    generate_comparison_charts(
        comparisons,
        str(directory / "charts")
    )

    statuses = Counter(
        item.status for item in comparisons
    )

    before_issues = median(
        len(report.issues)
        for report in before_reports
    )

    after_issues = median(
        len(report.issues)
        for report in after_reports
    )

    before_high = median(
        sum(
            issue.severity == "high"
            for issue in report.issues
        )
        for report in before_reports
    )

    after_high = median(
        sum(
            issue.severity == "high"
            for issue in report.issues
        )
        for report in after_reports
    )

    def render_rows(source: str) -> str:

        rows = []

        for item in comparisons:

            if item.source != source:
                continue

            target = (
                urlsplit(item.target).path
                if source == "HTTP"
                else item.target
            )

            improvement = (
                f"{item.improvement_percent:+.2f}%"
                if item.improvement_percent is not None
                else "N/A"
            )

            rows.append(f"""
                <tr>
                    <td>{escape(target)}</td>
                    <td>{escape(item.metric)}</td>
                    <td>{item.before:.2f}</td>
                    <td>{item.after:.2f}</td>
                    <td>{escape(item.unit)}</td>
                    <td class="{escape(item.status)}">
                        {improvement}
                    </td>
                    <td class="{escape(item.status)}">
                        {escape(item.status.upper())}
                    </td>
                </tr>
            """)

        return "".join(rows)

    def render_table(source: str) -> str:

        return f"""
        <section class="card">
            <h2>{escape(source)} Performance Comparison</h2>

            <div class="table-wrapper">
                <table>
                    <thead>
                        <tr>
                            <th>Target</th>
                            <th>Metric</th>
                            <th>Before</th>
                            <th>After</th>
                            <th>Unit</th>
                            <th>Improvement</th>
                            <th>Status</th>
                        </tr>
                    </thead>
                    <tbody>
                        {render_rows(source)}
                    </tbody>
                </table>
            </div>
        </section>
        """

    html = f"""
<!DOCTYPE html>
<html lang="en">

<head>
    <meta charset="UTF-8">

    <meta name="viewport"
          content="width=device-width, initial-scale=1.0">

    <title>Performance Optimization Report</title>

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
            padding: 40px;
            margin: auto;
        }}

        h1 {{
            font-size: 36px;
            letter-spacing: -1.5px;
        }}

        h2 {{
            margin-top: 0;
            font-size: 23px;
        }}

        .subtitle {{
            color: #86868b;
            line-height: 1.8;
            margin-bottom: 32px;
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
            margin-bottom: 24px;
            min-width: 0;
            box-shadow: 0 4px 16px rgba(0,0,0,0.03);
        }}

        .metrics .card {{
            margin-bottom: 0;
        }}

        .label {{
            font-size: 14px;
            color: #86868b;
            margin-bottom: 12px;
        }}

        .value {{
            font-size: 30px;
            font-weight: 700;
        }}

        .charts {{
            display: grid;
            grid-template-columns: repeat(2, minmax(0, 1fr));
            gap: 20px;
        }}

        .charts img {{
            width: 100%;
            height: auto;
            display: block;
        }}

        .table-wrapper {{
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
        }}

        th {{
            background: #f5f5f7;
            color: #6e6e73;
            white-space: nowrap;
        }}

        td:nth-child(n+3) {{
            white-space: nowrap;
        }}

        .improved {{
            color: #248a3d;
            font-weight: 600;
        }}

        .degraded {{
            color: #d70015;
            font-weight: 600;
        }}

        .unchanged {{
            color: #86868b;
        }}

        footer {{
            text-align: center;
            color: #86868b;
            padding: 24px;
            font-size: 13px;
        }}

        @media (max-width: 900px) {{
            .container {{
                padding: 20px;
            }}

            .charts {{
                grid-template-columns: 1fr;
            }}
        }}
    </style>
</head>

<body>
<div class="container">

    <h1>Performance Optimization Report</h1>

    <div class="subtitle">
        Comparative performance analysis<br>
        Before experiments: {len(before_reports)}<br>
        After experiments: {len(after_reports)}<br>
        Aggregation method: median across experiments<br>
        Requests per endpoint:
            {before_reports[0].requests_per_endpoint}<br>
        Concurrency: {before_reports[0].concurrency}<br>
        Python iterations: {before_reports[0].iterations}<br>
        Positive improvement means better performance.
    </div>

    <div class="metrics">

        <div class="card">
            <div class="label">Improved Metrics</div>
            <div class="value improved">
                {statuses["improved"]}
            </div>
        </div>

        <div class="card">
            <div class="label">Degraded Metrics</div>
            <div class="value degraded">
                {statuses["degraded"]}
            </div>
        </div>

        <div class="card">
            <div class="label">Unchanged Metrics</div>
            <div class="value unchanged">
                {statuses["unchanged"]}
            </div>
        </div>

        <div class="card">
            <div class="label">Issues: Before / After</div>
            <div class="value">
                {before_issues:g} / {after_issues:g}
            </div>
        </div>

        <div class="card">
            <div class="label">High Severity: Before / After</div>
            <div class="value">
                {before_high:g} / {after_high:g}
            </div>
        </div>

    </div>

    <div class="charts">

        <div class="card">
            <img src="charts/http_latency_comparison.png"
                 alt="HTTP latency comparison">
        </div>

        <div class="card">
            <img src="charts/http_p95_comparison.png"
                 alt="HTTP P95 comparison">
        </div>

        <div class="card">
            <img src="charts/http_rps_comparison.png"
                 alt="HTTP throughput comparison">
        </div>

        <div class="card">
            <img src="charts/python_comparison.png"
                 alt="Python execution comparison">
        </div>

        <div class="card">
            <img src="charts/sql_comparison.png"
                 alt="SQL execution comparison">
        </div>

    </div>

    {render_table("HTTP")}

    {render_table("Python")}

    {render_table("SQL")}

    <footer>
        Automated Web Application Performance Analyzer
        &copy; 2026
    </footer>

</div>
</body>
</html>
"""

    (directory / "comparison.html").write_text(
        html,
        encoding="utf-8"
    )