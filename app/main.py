from flask import Flask, request, jsonify, render_template_string
from asgiref.wsgi import WsgiToAsgi
import psycopg2
import os


app = Flask(__name__)


# Helper function to get DB connection
def get_conn():
    return psycopg2.connect(
        host=os.environ["DB_HOST"],
        database=os.environ["DB_NAME"],
        user=os.environ["DB_USER"],
        password=os.environ["DB_PASSWORD"],
    )


def ensure_items_table():
    try:
        with get_conn() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    "CREATE TABLE IF NOT EXISTS items (id SERIAL PRIMARY KEY, name TEXT UNIQUE);"
                )
    except Exception:
        # Ignore on startup if DB unavailable
        pass


# Root endpoint: HTML form for add/remove
@app.route("/", methods=["GET", "POST"])
def index():
    message = ""


    if request.method == "POST":
        action = request.form.get("action")
        name = request.form.get("name")


        if not name:
            message = "Name is required"
        else:
            ensure_items_table()
            try:
                with get_conn() as conn:
                    with conn.cursor() as cur:
                        if action == "add":
                            cur.execute(
                                "INSERT INTO items (name) VALUES (%s) ON CONFLICT DO NOTHING;",
                                (name,),
                            )
                            message = f"Added {name}"
                        elif action == "remove":
                            cur.execute("DELETE FROM items WHERE name = %s;", (name,))
                            if cur.rowcount:
                                message = f"Removed {name}"
                            else:
                                message = f"{name} not found"
                    # commit happens on context manager exit
            except Exception:
                message = "Database error"


    html = '''
    <!DOCTYPE html>
    <html>
    <head>
    <title>Flask DB Form</title>
    </head>
    <body>
    <h1>Manage Items</h1>
    <form method="POST">
    <input type="text" name="name" placeholder="Item name" required>
    <button type="submit" name="action" value="add">Add</button>
    <button type="submit" name="action" value="remove">Remove</button>
    </form>
    <p>{{ message }}</p>
    </body>
    </html>
    '''
    # Fetch all items and append to message
    try:
        ensure_items_table()
        with get_conn() as conn:
            with conn.cursor() as cur:
                cur.execute("SELECT name FROM items ORDER BY id;")
                rows = [r[0] for r in cur.fetchall()]
        if rows:
            items_str = ", ".join(rows)
            message = f"{message} — Items: {items_str}" if message else f"Items: {items_str}"
    except Exception:
        # If DB isn't available, leave message unchanged
        pass

    return render_template_string(html, message=message)


asgi_app = WsgiToAsgi(app)