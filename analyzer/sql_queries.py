ANALYTICS_QUERIES = {
    "get_summary": """
        SELECT
            COUNT(id) AS total_orders,
            COALESCE(SUM(total_price), 0) AS total_revenue,
            AVG(total_price) AS average_order_value
        FROM orders
        WHERE status = 'completed'
    """,

    "get_top_products": """
        SELECT
            p.id AS product_id,
            p.name,
            COALESCE(SUM(o.quantity), 0) AS total_quantity,
            COALESCE(SUM(o.total_price), 0) AS total_revenue
        FROM products p
        JOIN orders o ON p.id = o.product_id
        WHERE o.status = 'completed'
        GROUP BY p.id, p.name
        ORDER BY total_quantity DESC
        LIMIT 10
    """,

    "get_top_users": """
        SELECT
            u.id AS user_id,
            u.name,
            COUNT(o.id) AS total_orders,
            COALESCE(SUM(o.total_price), 0) AS total_spent
        FROM users u
        JOIN orders o ON u.id = o.user_id
        WHERE o.status = 'completed'
        GROUP BY u.id, u.name
        ORDER BY total_spent DESC
        LIMIT 10
    """,

    "get_sales_by_category": """
        SELECT
            p.category,
            COUNT(o.id) AS total_orders,
            COALESCE(SUM(o.total_price), 0) AS total_revenue
        FROM products p
        JOIN orders o ON p.id = o.product_id
        WHERE o.status = 'completed'
        GROUP BY p.category
        ORDER BY total_revenue DESC
    """,

    "get_daily_sales": """
        SELECT
            DATE(created_at) AS date,
            COUNT(id) AS total_orders,
            COALESCE(SUM(total_price), 0) AS total_revenue
        FROM orders
        WHERE status = 'completed'
        GROUP BY DATE(created_at)
        ORDER BY DATE(created_at)
    """
}