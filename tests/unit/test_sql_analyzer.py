from analyzer.models import QueryAnalysisResult, QueryPlanNode
from analyzer.sql_analyzer import detect_sql_bottlenecks, extract_plan_nodes


def create_node(**kwargs):
    defaults = {
        "node_type": "Seq Scan",
        "relation_name": "orders",
        "index_name": None,
        "actual_rows": 100,
        "actual_loops": 1,
        "actual_total_time": 10.0,
        "planned_rows": 100,
        "rows_removed_by_filter": 0,
        "shared_hit_blocks": 10,
        "shared_read_blocks": 0,
        "sort_method": None,
        "sort_space_type": None,
    }

    defaults.update(kwargs)

    return QueryPlanNode(**defaults)


def create_query_result(nodes, execution_time=50.0):
    return QueryAnalysisResult(
        query_name="test_query",
        query="SELECT * FROM orders",
        planning_time=1.0,
        execution_time=execution_time,
        nodes=nodes,
        execution_plan={},
    )


def test_extract_single_plan_node():
    plan = {
        "Node Type": "Seq Scan",
        "Relation Name": "orders",
        "Actual Rows": 100,
        "Actual Loops": 1,
        "Actual Total Time": 15.0,
        "Plan Rows": 100,
        "Rows Removed by Filter": 20,
        "Shared Hit Blocks": 10,
        "Shared Read Blocks": 5,
    }

    nodes = extract_plan_nodes(plan)

    assert len(nodes) == 1

    node = nodes[0]

    assert node.node_type == "Seq Scan"
    assert node.relation_name == "orders"
    assert node.actual_rows == 100
    assert node.actual_loops == 1
    assert node.actual_total_time == 15.0
    assert node.planned_rows == 100
    assert node.rows_removed_by_filter == 20
    assert node.shared_hit_blocks == 10
    assert node.shared_read_blocks == 5


def test_extract_nested_plan_nodes():
    plan = {
        "Node Type": "Hash Join",
        "Actual Rows": 100,
        "Actual Loops": 1,
        "Actual Total Time": 30.0,
        "Plan Rows": 100,
        "Plans": [
            {
                "Node Type": "Seq Scan",
                "Relation Name": "orders",
                "Actual Rows": 100,
                "Actual Loops": 1,
                "Actual Total Time": 10.0,
                "Plan Rows": 100,
            },
            {
                "Node Type": "Hash",
                "Actual Rows": 50,
                "Actual Loops": 1,
                "Actual Total Time": 5.0,
                "Plan Rows": 50,
                "Plans": [
                    {
                        "Node Type": "Seq Scan",
                        "Relation Name": "users",
                        "Actual Rows": 50,
                        "Actual Loops": 1,
                        "Actual Total Time": 3.0,
                        "Plan Rows": 50,
                    }
                ],
            },
        ],
    }

    nodes = extract_plan_nodes(plan)

    assert len(nodes) == 4

    assert nodes[0].node_type == "Hash Join"
    assert nodes[1].node_type == "Seq Scan"
    assert nodes[2].node_type == "Hash"
    assert nodes[3].node_type == "Seq Scan"

    assert nodes[1].relation_name == "orders"
    assert nodes[3].relation_name == "users"


def test_extract_index_scan():
    plan = {
        "Node Type": "Index Scan",
        "Relation Name": "orders",
        "Index Name": "ix_orders_user_id",
        "Actual Rows": 10,
        "Actual Loops": 1,
        "Actual Total Time": 1.5,
        "Plan Rows": 10,
    }

    nodes = extract_plan_nodes(plan)

    assert len(nodes) == 1
    assert nodes[0].node_type == "Index Scan"
    assert nodes[0].index_name == "ix_orders_user_id"


def test_extract_sort_node():
    plan = {
        "Node Type": "Sort",
        "Actual Rows": 10000,
        "Actual Loops": 1,
        "Actual Total Time": 150.0,
        "Plan Rows": 10000,
        "Sort Method": "external merge",
        "Sort Space Type": "Disk",
    }

    nodes = extract_plan_nodes(plan)

    assert len(nodes) == 1
    assert nodes[0].sort_method == "external merge"
    assert nodes[0].sort_space_type == "Disk"


def test_detect_slow_query():
    result = create_query_result(nodes=[create_node()], execution_time=350.0)

    bottlenecks = detect_sql_bottlenecks(result)

    assert any(
        item.issue_type == "slow_query" and item.severity == "high"
        for item in bottlenecks
    )


def test_detect_large_sequential_scan():
    node = create_node(node_type="Seq Scan", actual_rows=50000, planned_rows=50000)

    result = create_query_result([node])

    bottlenecks = detect_sql_bottlenecks(result)

    assert any(
        item.issue_type == "large_sequential_scan" and item.severity == "medium"
        for item in bottlenecks
    )


def test_detect_sequential_scan_with_filtered_rows():
    node = create_node(
        node_type="Seq Scan",
        actual_rows=100,
        planned_rows=100,
        rows_removed_by_filter=50000,
    )

    result = create_query_result([node])

    bottlenecks = detect_sql_bottlenecks(result)

    assert any(item.issue_type == "large_sequential_scan" for item in bottlenecks)


def test_detect_disk_sort():
    node = create_node(
        node_type="Sort", sort_method="external merge", sort_space_type="Disk"
    )

    result = create_query_result([node])

    bottlenecks = detect_sql_bottlenecks(result)

    assert any(
        item.issue_type == "disk_sort" and item.severity == "high"
        for item in bottlenecks
    )


def test_detect_inaccurate_row_estimation():
    node = create_node(node_type="Index Scan", actual_rows=5000, planned_rows=100)

    result = create_query_result([node])

    bottlenecks = detect_sql_bottlenecks(result)

    assert any(
        item.issue_type == "inaccurate_row_estimation" and item.severity == "medium"
        for item in bottlenecks
    )


def test_ignore_top_n_sort_row_estimation():
    node = create_node(
        node_type="Sort",
        actual_rows=10,
        planned_rows=10000,
        sort_method="top-N heapsort",
        sort_space_type="Memory",
    )

    result = create_query_result([node])

    bottlenecks = detect_sql_bottlenecks(result)

    assert not any(
        item.issue_type == "inaccurate_row_estimation" for item in bottlenecks
    )


def test_detect_expensive_nested_loop():
    node = create_node(
        node_type="Nested Loop",
        actual_rows=100,
        planned_rows=100,
        actual_total_time=150.0,
        actual_loops=1,
    )

    result = create_query_result(nodes=[node], execution_time=180.0)

    bottlenecks = detect_sql_bottlenecks(result)

    assert any(
        item.issue_type == "expensive_nested_loop" and item.severity == "medium"
        for item in bottlenecks
    )


def test_detect_no_sql_bottlenecks():
    node = create_node(
        node_type="Index Scan", actual_rows=100, planned_rows=100, actual_total_time=5.0
    )

    result = create_query_result(nodes=[node], execution_time=10.0)

    bottlenecks = detect_sql_bottlenecks(result)

    assert bottlenecks == []


def test_detect_multiple_sql_bottlenecks():
    nodes = [
        create_node(node_type="Seq Scan", actual_rows=50000, planned_rows=50000),
        create_node(
            node_type="Sort", sort_method="external merge", sort_space_type="Disk"
        ),
    ]

    result = create_query_result(nodes=nodes, execution_time=500.0)

    bottlenecks = detect_sql_bottlenecks(result)

    issue_types = {item.issue_type for item in bottlenecks}

    assert issue_types == {"slow_query", "large_sequential_scan", "disk_sort"}
