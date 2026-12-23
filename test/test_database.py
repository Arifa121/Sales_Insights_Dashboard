from backend.analytics.database import get_connection, run_query

# Test 1: Database connection
conn = get_connection()
print("DuckDB connected successfully!")

# Test 2: Check whether sales view exists
tables = conn.execute("SHOW TABLES").fetchall()
print("Available views/tables:", tables)

# Test 3: Check total records
count = conn.execute(
    "SELECT COUNT(*) FROM sales"
).fetchone()[0]

print("Total sales records:", count)

# Test 4: Display sample records
rows = conn.execute(
    "SELECT * FROM sales LIMIT 5"
).fetchall()

print("Sample records:")
for row in rows:
    print(row)

conn.close()

# Test 5: Test your reusable query function
result = run_query("""
    SELECT region, SUM(revenue) AS total_revenue
    FROM sales
    GROUP BY region
    ORDER BY total_revenue DESC
""")

print("\nRevenue by region:")
print(result)