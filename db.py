import os
import sqlite3

DB_PATH = os.path.join(os.path.dirname(__file__), "recipes.db")
DIFFICULTIES = ("easy", "medium", "hard")


def get_conn():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db():
    with get_conn() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS recipes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                difficulty TEXT NOT NULL CHECK(difficulty IN ('easy', 'medium', 'hard')),
                cooking_time INTEGER NOT NULL CHECK(cooking_time > 0),
                steps TEXT NOT NULL DEFAULT ''
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS ingredients (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                recipe_id INTEGER NOT NULL,
                name TEXT NOT NULL,
                quantity REAL NOT NULL CHECK(quantity > 0),
                unit TEXT NOT NULL,
                FOREIGN KEY (recipe_id) REFERENCES recipes(id) ON DELETE CASCADE
            )
        """)


def _with_ingredients(conn, rows):
    recipes = [dict(r) for r in rows]
    for r in recipes:
        ing = conn.execute(
            "SELECT * FROM ingredients WHERE recipe_id = ? ORDER BY id", (r["id"],)
        ).fetchall()
        r["ingredients"] = [dict(i) for i in ing]
    return recipes


def get_recipes(difficulty=None, max_time=None):
    where, params = [], []
    if difficulty:
        where.append("difficulty = ?")
        params.append(difficulty)
    if max_time is not None:
        where.append("cooking_time <= ?")
        params.append(max_time)
    clause = f" WHERE {' AND '.join(where)}" if where else ""

    with get_conn() as conn:
        rows = conn.execute(f"SELECT * FROM recipes{clause} ORDER BY id DESC", params).fetchall()
        total = conn.execute(
            f"SELECT COALESCE(SUM(cooking_time), 0) FROM recipes{clause}", params
        ).fetchone()[0]
        recipes = _with_ingredients(conn, rows)

    return {"recipes": recipes, "total_cooking_time": total, "count": len(recipes)}


def get_recipe(recipe_id):
    with get_conn() as conn:
        row = conn.execute("SELECT * FROM recipes WHERE id = ?", (recipe_id,)).fetchone()
        return _with_ingredients(conn, [row])[0] if row else None


def create_recipe(name, difficulty, cooking_time, steps=""):
    with get_conn() as conn:
        cur = conn.execute(
            "INSERT INTO recipes (name, difficulty, cooking_time, steps) VALUES (?, ?, ?, ?)",
            (name, difficulty, cooking_time, steps),
        )
        new_id = cur.lastrowid
    return get_recipe(new_id)


def update_recipe(recipe_id, name, difficulty, cooking_time, steps):
    with get_conn() as conn:
        conn.execute(
            "UPDATE recipes SET name = ?, difficulty = ?, cooking_time = ?, steps = ? WHERE id = ?",
            (name, difficulty, cooking_time, steps, recipe_id),
        )
    return get_recipe(recipe_id)


def delete_recipe(recipe_id):
    with get_conn() as conn:
        conn.execute("DELETE FROM recipes WHERE id = ?", (recipe_id,))


def add_ingredient(recipe_id, name, quantity, unit):
    with get_conn() as conn:
        cur = conn.execute(
            "INSERT INTO ingredients (recipe_id, name, quantity, unit) VALUES (?, ?, ?, ?)",
            (recipe_id, name, quantity, unit),
        )
        row = conn.execute("SELECT * FROM ingredients WHERE id = ?", (cur.lastrowid,)).fetchone()
    return dict(row)


def delete_ingredient(ingredient_id):
    with get_conn() as conn:
        return conn.execute("DELETE FROM ingredients WHERE id = ?", (ingredient_id,)).rowcount > 0
