import db

def get_all_classes():
    sql = "SELECT title, value FROM classes ORDER BY id"
    result = db.query(sql)

    classes = {}
    for title, value in result:
        classes[title] = []
    for title, value in result:
        classes[title].append(value)

    return classes


def get_classes(recipe_id):
    sql = "SELECT title, value FROM item_classes WHERE recipe_id = ?"
    return db.query(sql, [recipe_id])

def add_recipe(name, cooking_time, ingredients, instructions, user_id, classes):
    sql = """INSERT INTO recipes
              (name, cooking_time, ingredients, instructions, user_id)
              VALUES (?, ?, ?, ?, ?)"""
    db.execute(sql, [name, cooking_time, ingredients, instructions, user_id])

    recipe_id = db.last_insert_id()

    sql = "INSERT INTO item_classes (recipe_id, title, value) VALUES (?, ?, ?)"
    for title, value in classes:
        db.execute(sql, [recipe_id, title,  value])

def get_recipes():
    sql = """SELECT recipes.id, recipes.name,
                    users.id AS user_id,
                    users.username,
                    AVG(reviews.rating) AS rating,
                    COUNT(reviews.id) AS review_count
             FROM recipes
             JOIN users ON recipes.user_id = users.id
             LEFT JOIN reviews ON recipes.id = reviews.recipe_id
             GROUP BY recipes.id
             ORDER BY recipes.id DESC"""
    return db.query(sql)

def get_recipe(recipe_id):
    sql = """SELECT recipes.id,
                    recipes.name,
                    recipes.cooking_time,
                    recipes.ingredients,
                    recipes.instructions,
                    users.id user_id,
                    users.username
            FROM recipes, users
            WHERE recipes.user_id = users.id AND recipes.id = ?"""
    return db.query(sql,[recipe_id])[0]

def update_recipe(recipe_id, name, cooking_time, ingredients, instructions, classes):
    sql = """UPDATE recipes SET name = ?,
                                cooking_time = ?,
                                ingredients = ?,
                                instructions = ?
                            WHERE id = ?"""
    db.execute(sql, [name, cooking_time, ingredients, instructions, recipe_id])

    sql = "DELETE FROM item_classes WHERE recipe_id = ?"
    db.execute(sql, [recipe_id])

    sql = "INSERT INTO item_classes (recipe_id, title, value) VALUES (?, ?, ?)"
    for title, value in classes:
        db.execute(sql, [recipe_id, title,  value])

def remove_recipe(recipe_id):
    sql = "DELETE FROM item_classes WHERE recipe_id = ?"
    db.execute(sql, [recipe_id])

    sql = "DELETE FROM recipes WHERE id = ?"
    db.execute(sql, [recipe_id])


def find_recipes(query):
    sql = """SELECT id, name
             FROM recipes
             WHERE name LIKE ? OR INGREDIENTS LIKE ?
             ORDER BY id DESC"""
    return db.query(sql, ["%" + query + "%", "%" + query + "%" ])

def add_review(recipe_id, user_id, rating, comment):
    sql = """
        INSERT INTO reviews
        (recipe_id, user_id, rating, comment)
        VALUES (?, ?, ?, ?)"""

    db.execute(sql, [recipe_id, user_id, rating, comment])


def get_reviews(recipe_id):
    sql = """SELECT reviews.comment,
                    reviews.rating,
                    reviews.created_at,
                    users.username,
                    reviews.user_id
                    FROM reviews
                    JOIN users ON reviews.user_id = users.id
                    WHERE reviews.recipe_id = ?
                    ORDER BY reviews.created_at DESC"""

    result = db.query(sql, [recipe_id])

    return result

def has_review(recipe_id, user_id):
    """Tarkistaa, onko käyttäjä arvostellut reseptin."""
    sql = """SELECT 1 FROM reviews
             WHERE recipe_id = ? AND user_id = ?"""
    result = db.query(sql, [recipe_id, user_id])
    return len(result) > 0


def get_average_rating(recipe_id):
    sql = "SELECT AVG(rating), COUNT(*) FROM reviews WHERE recipe_id = ?"

    result = db.query(sql, [recipe_id])

    return result[0]

def update_review(recipe_id, user_id, rating, comment):
    sql = """UPDATE reviews
        SET rating = ?, comment = ?
        WHERE recipe_id = ? AND user_id = ?"""

    db.execute(sql, [rating, comment, recipe_id, user_id]) 


def get_review(recipe_id, user_id):
    sql = """
        SELECT rating, comment
        FROM reviews
        WHERE recipe_id = ? AND user_id = ?"""

    result = db.query(sql, [recipe_id, user_id])

    if result:
        return result[0]

    return None