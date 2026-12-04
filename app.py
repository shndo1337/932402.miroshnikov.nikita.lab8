from flask import Flask, jsonify, request
import db

app = Flask(__name__, static_folder="public", static_url_path="")
db.init_db()


def err(msg, code):
    return jsonify({"error": msg}), code


def parse_recipe(data, old=None):
    name = (data.get("name") if "name" in data else (old["name"] if old else "")) or ""
    name = name.strip()
    if not name:
        return None, "Укажите название рецепта"

    difficulty = data.get("difficulty", old["difficulty"] if old else "easy")
    if difficulty not in db.DIFFICULTIES:
        return None, "Сложность: easy, medium или hard"

    try:
        cooking_time = int(data.get("cooking_time", old["cooking_time"] if old else 0))
    except (TypeError, ValueError):
        return None, "Время должно быть целым числом"
    if cooking_time <= 0:
        return None, "Время должно быть больше 0"

    steps = (data.get("steps", old["steps"] if old else "") or "").strip()
    return {"name": name, "difficulty": difficulty, "cooking_time": cooking_time, "steps": steps}, None


@app.get("/")
def index():
    return app.send_static_file("index.html")


@app.get("/api/recipes")
def list_recipes():
    difficulty = request.args.get("difficulty") or None
    if difficulty and difficulty not in db.DIFFICULTIES:
        return err("Некорректная сложность", 400)

    raw_time = request.args.get("max_time")
    max_time = None
    if raw_time:
        try:
            max_time = int(raw_time)
            if max_time <= 0:
                raise ValueError
        except ValueError:
            return err("max_time должен быть > 0", 400)

    return jsonify(db.get_recipes(difficulty, max_time))


@app.get("/api/recipes/<int:recipe_id>")
def get_recipe(recipe_id):
    recipe = db.get_recipe(recipe_id)
    return jsonify(recipe) if recipe else err("Рецепт не найден", 404)


@app.post("/api/recipes")
def create_recipe():
    payload, error_msg = parse_recipe(request.get_json(silent=True) or {})
    if error_msg:
        return err(error_msg, 400)
    return jsonify(db.create_recipe(**payload)), 201


@app.put("/api/recipes/<int:recipe_id>")
def update_recipe(recipe_id):
    old = db.get_recipe(recipe_id)
    if not old:
        return err("Рецепт не найден", 404)
    payload, error_msg = parse_recipe(request.get_json(silent=True) or {}, old)
    if error_msg:
        return err(error_msg, 400)
    return jsonify(db.update_recipe(recipe_id, **payload))


@app.delete("/api/recipes/<int:recipe_id>")
def delete_recipe(recipe_id):
    if not db.get_recipe(recipe_id):
        return err("Рецепт не найден", 404)
    db.delete_recipe(recipe_id)
    return "", 204


@app.post("/api/recipes/<int:recipe_id>/ingredients")
def add_ingredient(recipe_id):
    if not db.get_recipe(recipe_id):
        return err("Рецепт не найден", 404)
    data = request.get_json(silent=True) or {}
    name = (data.get("name") or "").strip()
    unit = (data.get("unit") or "").strip()
    try:
        qty = float(data.get("quantity"))
    except (TypeError, ValueError):
        return err("Количество должно быть числом", 400)
    if not name or not unit or qty <= 0:
        return err("Заполните название, единицу и количество > 0", 400)
    return jsonify(db.add_ingredient(recipe_id, name, qty, unit)), 201


@app.delete("/api/ingredients/<int:ingredient_id>")
def delete_ingredient(ingredient_id):
    return ("", 204) if db.delete_ingredient(ingredient_id) else err("Ингредиент не найден", 404)


if __name__ == "__main__":
    app.run(port=4000)
