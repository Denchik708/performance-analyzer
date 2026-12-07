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
            p.name AS product_name,
            top_products.total_quantity,
            top_products.total_revenue
        FROM products p
        JOIN (
            SELECT
                product_id,
                COALESCE(SUM(quantity), 0) AS total_quantity,
                COALESCE(SUM(total_price), 0) AS total_revenue
            FROM orders
            WHERE status = 'completed'
            GROUP BY product_id
            ORDER BY SUM(quantity) DESC, product_id
            LIMIT 10
        ) AS top_products
            ON p.id = top_products.product_id
        ORDER BY top_products.total_quantity DESC, p.id
    """,

    "get_top_users": """
        SELECT
            u.id AS user_id,
            u.name AS user_name,
            top_users.total_orders,
            top_users.total_spent
        FROM users u
        JOIN (
            SELECT
                user_id,
                COUNT(id) AS total_orders,
                COALESCE(SUM(total_price), 0) AS total_spent
            FROM orders
            WHERE status = 'completed'
            GROUP BY user_id
            ORDER BY SUM(total_price) DESC, user_id
            LIMIT 10
        ) AS top_users
            ON u.id = top_users.user_id
        ORDER BY top_users.total_spent DESC, u.id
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