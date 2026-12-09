import json

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from analyzer.models import QueryAnalysisResult, QueryPlanNode, SQLBottleneck


def extract_plan_nodes(plan: dict) -> list[QueryPlanNode]:
    nodes = []

    node = QueryPlanNode(
        node_type=plan["Node Type"],
        relation_name=plan.get("Relation Name"),
        index_name=plan.get("Index Name"),
        actual_rows=plan.get("Actual Rows", 0),
        actual_loops=plan.get("Actual Loops", 0),
        actual_total_time=plan.get("Actual Total Time", 0.0),
        planned_rows=plan.get("Plan Rows", 0),
        rows_removed_by_filter=plan.get("Rows Removed by Filter", 0),
        shared_hit_blocks=plan.get("Shared Hit Blocks", 0),
        shared_read_blocks=plan.get("Shared Read Blocks", 0),
        sort_method=plan.get("Sort Method"),
        sort_space_type=plan.get("Sort Space Type"),
    )

    nodes.append(node)

    for child in plan.get("Plans", []):
        nodes.extend(extract_plan_nodes(child))

    return nodes


async def analyze_query(
    session: AsyncSession, query_name: str, query: str
) -> QueryAnalysisResult:

    explain_query = text(f"EXPLAIN (ANALYZE, BUFFERS, FORMAT JSON) {query}")

    result = await session.execute(explain_query)

    raw_plan = result.scalar_one()

    if isinstance(raw_plan, str):
        raw_plan = json.loads(raw_plan)

    execution_plan = raw_plan[0]

    nodes = extract_plan_nodes(execution_plan["Plan"])

    return QueryAnalysisResult(
        query_name=query_name,
        query=query,
        planning_time=execution_plan.get("Planning Time", 0.0),
        execution_time=execution_plan.get("Execution Time", 0.0),
        nodes=nodes,
        execution_plan=execution_plan,
    )


def detect_sql_bottlenecks(
    result: QueryAnalysisResult,
    execution_threshold: float = 200.0,
    scan_rows_threshold: int = 10000,
) -> list[SQLBottleneck]:

    bottlenecks = []

    if result.execution_time >= execution_threshold:
        bottlenecks.append(
            SQLBottleneck(
                query_name=result.query_name,
                node_type="Query",
                issue_type="slow_query",
                severity="high",
                description=(
                    f"Execution time: {result.execution_time:.2f} ms "
                    f"(threshold: {execution_threshold} ms)"
                ),
                recommendation=("Review execution plan and optimize SQL query."),
            )
        )

    for node in result.nodes:
        if node.actual_loops == 0:
            continue

        scanned_rows = (
            node.actual_rows + node.rows_removed_by_filter
        ) * node.actual_loops

        if node.node_type == "Seq Scan" and scanned_rows >= scan_rows_threshold:
            bottlenecks.append(
                SQLBottleneck(
                    query_name=result.query_name,
                    node_type=node.node_type,
                    issue_type="large_sequential_scan",
                    severity="medium",
                    description=(
                        f"Sequential scan on {node.relation_name}: "
                        f"approximately {scanned_rows} rows examined"
                    ),
                    recommendation=(
                        "Review filter selectivity and consider appropriate indexes."
                    ),
                )
            )

        if node.sort_space_type == "Disk":
            bottlenecks.append(
                SQLBottleneck(
                    query_name=result.query_name,
                    node_type=node.node_type,
                    issue_type="disk_sort",
                    severity="high",
                    description="Sorting operation uses disk space",
                    recommendation=("Review sorting operations, indexes and work_mem."),
                )
            )

        if (
            node.actual_rows > 0
            and node.planned_rows > 0
            and node.sort_method != "top-N heapsort"
        ):
            ratio = max(
                node.actual_rows / node.planned_rows,
                node.planned_rows / node.actual_rows,
            )

            if ratio >= 10:
                bottlenecks.append(
                    SQLBottleneck(
                        query_name=result.query_name,
                        node_type=node.node_type,
                        issue_type="inaccurate_row_estimation",
                        severity="medium",
                        description=(
                            f"Estimated rows: {node.planned_rows}, "
                            f"actual rows: {node.actual_rows}"
                        ),
                        recommendation=("Review PostgreSQL statistics and ANALYZE."),
                    )
                )

        if (
            node.node_type == "Nested Loop"
            and node.actual_total_time * node.actual_loops >= 100
        ):
            bottlenecks.append(
                SQLBottleneck(
                    query_name=result.query_name,
                    node_type=node.node_type,
                    issue_type="expensive_nested_loop",
                    severity="medium",
                    description="Potentially expensive nested loop",
                    recommendation=(
                        "Review join conditions, indexes "
                        "and alternative execution plans."
                    ),
                )
            )

    return bottlenecks
