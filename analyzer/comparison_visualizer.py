from pathlib import Path
from urllib.parse import urlsplit

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt

from analyzer.models import MetricComparison

from analyzer.visualizer import (
    configure_style,
    save_figure
)


def create_comparison_chart(
    comparisons: list[MetricComparison],
    source: str,
    metric: str,
    title: str,
    xlabel: str,
    filepath: Path
) -> None:

    results = [
        item for item in comparisons
        if item.source == source
        and item.metric == metric
    ]

    results.sort(
        key=lambda item: item.before,
        reverse=True
    )

    if source == "HTTP":
        labels = [
            urlsplit(item.target).path
            for item in results
        ]

    else:
        labels = [
            item.target.split(".")[-1]
            for item in results
        ]

    before_values = [
        item.before for item in results
    ]

    after_values = [
        item.after for item in results
    ]

    positions = list(range(len(labels)))

    fig, ax = plt.subplots(figsize=(11, 6))

    ax.barh(
        [position - 0.18 for position in positions],
        before_values,
        height=0.35,
        color="#9CA3AF",
        label="Before"
    )

    ax.barh(
        [position + 0.18 for position in positions],
        after_values,
        height=0.35,
        color="#3478F6",
        label="After"
    )

    ax.set_yticks(positions, labels)
    ax.invert_yaxis()

    ax.set_title(title)
    ax.set_xlabel(xlabel)

    ax.legend()

    save_figure(fig, filepath)


def generate_comparison_charts(
    comparisons: list[MetricComparison],
    output_dir: str
) -> None:

    configure_style()

    directory = Path(output_dir)
    directory.mkdir(parents=True, exist_ok=True)

    charts = [
        (
            "HTTP",
            "average_latency",
            "HTTP latency: before and after",
            "Response time, ms",
            "http_latency_comparison.png"
        ),
        (
            "HTTP",
            "p95",
            "HTTP P95: before and after",
            "Response time, ms",
            "http_p95_comparison.png"
        ),
        (
            "HTTP",
            "rps",
            "Throughput: before and after",
            "Requests per second",
            "http_rps_comparison.png"
        ),
        (
            "Python",
            "average_duration",
            "Python execution: before and after",
            "Execution time, ms",
            "python_comparison.png"
        ),
        (
            "SQL",
            "execution_time",
            "SQL execution: before and after",
            "Execution time, ms",
            "sql_comparison.png"
        )
    ]

    for source, metric, title, xlabel, filename in charts:

        create_comparison_chart(
            comparisons=comparisons,
            source=source,
            metric=metric,
            title=title,
            xlabel=xlabel,
            filepath=directory / filename
        )