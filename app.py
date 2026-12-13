import sqlite3
import secrets
import re
from flask import Flask, flash
from flask import abort, redirect, render_template, request, session
import config
import recipes
import re
import users
import db
import markupsafe


app = Flask(__name__)
app.secret_key = config.secret_key

@app.template_filter()
def show_lines(content):
    content = str(markupsafe.escape(content))
    content = content.replace("\n", "<br />")
    return markupsafe.Markup(content)

@app.before_request
def create_csrf_token():
    if "csrf_token" not in session:
        session["csrf_token"] = secrets.token_hex(16)
        
def require_login():
    if "user_id" not in session:
        abort(403)

def check_csrf():
    if "csrf_token" not in request.form:
        abort(403)
    if request.form["csrf_token"] != session["csrf_token"]:
        abort(403)

@app.route("/")
def index():
    all_recipes = recipes.get_recipes()
    return render_template("index.html", recipes=all_recipes)

@app.route("/user/<int:user_id>")
def show_user(user_id):
    user = users.get_user(user_id)
    if not user:
        abort(404)
    recipes = users.get_recipes(user_id)
    return render_template("show_user.html", user=user, recipes=recipes)


@app.route("/find_recipe")
def find_recipe():
    query = request.args.get("query", "")
    if query:
        results = recipes.find_recipes(query)
    else:
        query == ""
        results = []

    return render_template("find_recipe.html", query=query, results=results)

@app.route("/recipe/<int:recipe_id>")
def show_recipe(recipe_id):
    recipe = recipes.get_recipe(recipe_id)
    if not recipe:
        abort(404)
    
    classes = recipes.get_classes(recipe_id)
    reviews = recipes.get_reviews(recipe_id)
    average_rating, review_count = recipes.get_average_rating(recipe_id)

    return render_template("show_recipe.html", recipe=recipe, classes=classes, reviews=reviews, average_rating=average_rating,
        review_count=review_count)

@app.route("/new_recipe")
def new_recipe():
    require_login()
    classes = recipes.get_all_classes()
    return render_template("new_recipe.html", classes=classes)

@app.route("/create_recipe", methods=["POST"])
def create_recipe():
    require_login()
    check_csrf()

    name = request.form.get("name", "").strip()
    if not name or len(name) > 50:
        flash("Reseptin nimi puuttuu tai se on liian pitkä!")
        return redirect("/new_recipe")
    cooking_time = request.form["cooking_time"]
    if not cooking_time or not re.fullmatch("[1-9][0-9]{0,3}", cooking_time):
        flash("Valmistusajan pitää olla numero!")
        return redirect("/new_recipe")
    ingredients = request.form["ingredients"]
    if not ingredients or len(ingredients) > 1000:
        flash("Ainesosat puuttuvat tai ovat liian pitkät!")
        return redirect("/new_recipe")
    instructions= request.form["instructions"]
    if not instructions or len(instructions) > 1000:
        flash("Valmistusohjeet puuttuvat tai ovat liian pitkät!")
        return redirect("/new_recipe")
    user_id = session["user_id"]

    all_classes = recipes.get_all_classes()

    classes = []
    for entry in request.form.getlist("classes"):
        if entry:
            class_title, class_value = entry.split(":")
            if class_title not in all_classes:
                abort(403)
            if class_value not in all_classes[class_title]:
                abort(403)
            classes.append((class_title, class_value))
    recipes.add_recipe(name, cooking_time, ingredients, instructions, user_id, classes)

    return redirect("/")

@app.route("/create_review", methods=["POST"])
def create_review():
    require_login()
    check_csrf()

    
    recipe_id = request.form["recipe_id"]
    rating = request.form.get("rating", "").strip()
    if not rating.isdigit() or not 1 <= int(rating) <= 5:
        flash("Arvosanan pitää olla kokonaisluku väliltä 1-5!")
        return redirect(f"/recipe/{recipe_id}")
    comment = request.form.get("comment", "").strip()
    if not comment or len(comment) > 1000:
        flash("Kommentti puuttuu tai on liian pitkä!")
        return redirect(f"/recipe/{recipe_id}")

    if recipes.has_review(recipe_id, session["user_id"]):
        flash("Olet jo arvostellut tämän reseptin!")
        return redirect(f"/recipe/{recipe_id}")

    recipes.add_review(recipe_id, session["user_id"], int(rating), comment)

    return redirect(f"/recipe/{recipe_id}")

@app.route("/update_review", methods=["POST"])
def update_review():
    require_login()
    check_csrf()
        
    recipe_id = request.form["recipe_id"]
    rating = request.form.get("rating", "").strip()
    if not rating.isdigit() or not 1 <= int(rating) <= 5:
        flash("Arvosanan pitää olla kokonaisluku väliltä 1-5!")
        return redirect(f"/recipe/{recipe_id}")
    comment = request.form.get("comment", "").strip()
    if not comment or len(comment) > 1000:
        flash("Kommentti puuttuu tai on liian pitkä!")
        return redirect(f"/recipe/{recipe_id}")

    review = recipes.get_review(recipe_id, session["user_id"])

    if not review:
        abort(403)

    recipes.update_review(recipe_id, session["user_id"], int(rating), comment)

    return redirect(f"/recipe/{recipe_id}")

@app.route("/edit_review/<int:recipe_id>")
def edit_review(recipe_id):
    require_login()

    review = recipes.get_review(recipe_id, session["user_id"])

    if not review:
        abort(404)

    recipe = recipes.get_recipe(recipe_id)

    if not recipe:
        abort(404)

    return render_template("edit_review.html", review=review, recipe=recipe)

@app.route("/edit_recipe/<int:recipe_id>")
def edit_recipe(recipe_id):
    require_login()
    recipe = recipes.get_recipe(recipe_id)
    if not recipe:
        abort(404)
    if recipe["user_id"] != session["user_id"]:
        abort(403)
    all_classes = recipes.get_all_classes()
    classes = {}
    for my_class in all_classes:
        classes[my_class] = ""
    for entry in recipes.get_classes(recipe_id):
        classes[entry["title"]] = entry["value"]
    
    return render_template("edit_recipe.html", recipe=recipe, classes=classes, 
    all_classes=all_classes)

@app.route("/update_recipe", methods=["POST"])
def update_recipe():
    require_login()
    check_csrf()

    recipe_id = request.form["recipe_id"]
    recipe = recipes.get_recipe(recipe_id)
    if not recipe:
        abort(404)
    if recipe["user_id"] != session["user_id"]:
        abort(403)
    
    recipe_id = request.form["recipe_id"]
    name = request.form.get("name", "").strip()
    if not name or len(name) > 50:
        flash("Reseptin nimi puuttuu tai se on liian pitkä!")
        return redirect("/new_recipe")
    cooking_time = request.form["cooking_time"]
    if not cooking_time or not re.fullmatch("[1-9][0-9]{0,3}", cooking_time):
        flash("Valmistusajan pitää olla numero!")
        return redirect("/new_recipe")
    ingredients = request.form["ingredients"]
    if not ingredients or len(ingredients) > 1000:
        flash("Ainesosat puuttuvat tai ovat liian pitkät!")
        return redirect("/new_recipe")
    instructions= request.form["instructions"]
    if not instructions or len(instructions) > 1000:
        flash("Valmistusohjeet puuttuvat tai ovat liian pitkät!")
        return redirect("/new_recipe")

    all_classes = recipes.get_all_classes()

    classes = []
    for entry in request.form.getlist("classes"):
        if entry:
            class_title, class_value = entry.split(":")
            if class_title not in all_classes:
                abort(403)
            if class_value not in all_classes[class_title]:
                abort(403)
            classes.append((class_title, class_value))


    recipes.update_recipe(recipe_id, name, cooking_time, ingredients, instructions, classes)

    return redirect("/recipe/" + str(recipe_id))

@app.route("/remove_recipe/<int:recipe_id>",  methods=["GET", "POST"])
def remove_recipe(recipe_id):
    require_login()
    recipe = recipes.get_recipe(recipe_id)
    if recipe["user_id"] != session["user_id"]:
        abort(403)
    
    if request.method == "GET":
        return render_template("remove_recipe.html", recipe=recipe)

    if request.method == "POST":
        check_csrf()
        if "remove" in request.form:
            recipes.remove_recipe(recipe_id)
            return redirect("/")

        else:
            return redirect("/recipe/" + str(recipe_id))


@app.route("/register")
def register():
    return render_template("register.html")

@app.route("/create", methods=["POST"])
def create():
    check_csrf()

    username = request.form.get("username", "").strip()
    password1 = request.form.get("password1", "")
    password2 = request.form.get("password2", "")

    if len(username) < 3 or len(username) > 30:
        flash("VIRHE: käyttäjätunnuksen pituus pitää olla 3-30 merkkiä")
        return redirect("/register")
    if len(password1) < 3 or len(password1) > 30:
        flash("VIRHE: käyttäjätunnuksen pituus pitää olla 3-30 merkkiä")
        return redirect("/register")

    if not password1.strip():
        flash("VIRHE: salasana ei voi olla pelkkiä välilyöntejä")
        return redirect("/register")

    if password1 != password2:
        flash("VIRHE: salasanat eivät ole samat")
        return redirect("/register")


    try:
        users.create_user(username, password1)
    except sqlite3.IntegrityError:
        flash("VIRHE: tunnus on jo varattu")
        return redirect("/register")

    flash("Käyttäjätunnus luotu onnistuneesti!")
    return redirect("/login")

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "GET":
        return render_template("login.html")

    if request.method == "POST":
        check_csrf()
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")

        if not username or not password:
            flash("VIRHE: tunnus ja salasana ovat pakollisia")
            return redirect("/login")


        user_id = users.check_login(username, password)
        if user_id:
            session["user_id"] = user_id
            session["username"] = username
            session["csrf_token"] = secrets.token_hex(16)
            return redirect("/")
        else:
            flash("VIRHE: väärä tunnus tai salasana")
            return redirect("/login")



@app.route("/logout")
def logout():
    if "user_id" in session:
        del session["user_id"]
        del session["username"]
    return redirect("/")