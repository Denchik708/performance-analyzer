import asyncio

from sqlalchemy import text

from app.core.database import async_session

from analyzer.sql_queries import ANALYTICS_QUERIES

from analyzer.sql_analyzer import (
    analyze_query,
    detect_sql_bottlenecks
)

from analyzer.reporter import (
    save_sql_analysis_report,
    save_sql_bottleneck_report
)


async def main() -> None:
    results = []
    bottlenecks = []

    async with async_session() as session:
        await session.execute(
            text("SET TRANSACTION READ ONLY")
        )

        await session.execute(
            text("SET LOCAL statement_timeout = '30s'")
        )

        for query_name, query in ANALYTICS_QUERIES.items():

            result = await analyze_query(
                session=session,
                query_name=query_name,
                query=query
            )

            results.append(result)

            query_bottlenecks = detect_sql_bottlenecks(result)

            bottlenecks.extend(query_bottlenecks)

            print(f"\n--- {result.query_name} ---")

            print(
                f"Planning time: "
                f"{result.planning_time:.2f} ms"
            )

            print(
                f"Execution time: "
                f"{result.execution_time:.2f} ms"
            )

            print(f"Plan nodes: {len(result.nodes)}")

            for node in result.nodes:
                print(
                    f"  {node.node_type} | "
                    f"Rows: {node.actual_rows} | "
                    f"Loops: {node.actual_loops} | "
                    f"Time: {node.actual_total_time:.2f} ms"
                )

    print("\n--- Detected SQL bottlenecks ---")
    print(f"Total issues: {len(bottlenecks)}")

    for bottleneck in bottlenecks:
        print(f"\nQuery: {bottleneck.query_name}")
        print(f"Node: {bottleneck.node_type}")
        print(f"Issue: {bottleneck.issue_type}")
        print(f"Severity: {bottleneck.severity}")
        print(f"Description: {bottleneck.description}")
        print(f"Recommendation: {bottleneck.recommendation}")

    save_sql_analysis_report(
        results,
        "reports/sql_analysis_report.json"
    )

    save_sql_bottleneck_report(
        bottlenecks,
        "reports/sql_bottleneck_report.json"
    )

    print("\nSQL reports successfully saved")


if __name__ == "__main__":
    asyncio.run(main())