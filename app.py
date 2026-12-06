import os
import sqlite3
import uuid


from flask import Flask, flash, redirect, render_template, request, session
from werkzeug.security import check_password_hash, generate_password_hash


from helpers import (CATEGORIES, OCCASIONS, SEASONS, generate_outfit, get_temperature,
                    login_required, save_image, weather_rules)


app = Flask(__name__)
app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "change-me-for-your-final-project")
app.config["MAX_CONTENT_LENGTH"] = 16 * 1024 * 1024  # 16 MB uploads max


UPLOAD_FOLDER = os.path.join(app.root_path, "static", "uploads")
DATABASE = os.path.join(app.root_path, "closet.db")
ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg"}

# Consulted AI about hashing method 
# "pbkdf2:sha256" works on every Python. Werkzeug's default (scrypt) is missing from some Python builds, such as the one that comes with macOS, and sign up would crash.
HASH_METHOD = "pbkdf2:sha256"

# database helpers functions
def db_execute(query, *args):
   """Run a SQL query. SELECTs return a list of rows (dicts); INSERTs return the new id."""
   # This is basically our version of db.execute from CS50's library, but with a few tweaks
   # Query is the SQL text,
   # Open closet.db, run the query, and return the results (or new id for INSERTs)
   connection = sqlite3.connect(DATABASE)
   # consulted https://stackoverflow.com/questions/3300464/how-can-i-get-dictionaries-instead-of-tuples-from-sqlite3-in-python
   connection.row_factory = sqlite3.Row
   cursor = connection.execute(query, args)
   # If the query is a SELECT, return a list of dicts (one per row). If it's an INSERT, return the new id. Otherwise commit and return nothing.
   if query.strip().upper().startswith("SELECT"):
       result = [dict(row) for row in cursor.fetchall()]
   else:
       connection.commit()
       result = cursor.lastrowid
   connection.close()
   return result

def setup():
   """Create the uploads folder and the database tables if they don't exist yet."""
   # Make static/uploads/. exist_ok=True means "no error if it already exists"
   # Read schema.sql and run it to create the tables (users, items, outfits, outfit_items, wear_log)
   os.makedirs(UPLOAD_FOLDER, exist_ok=True)
   with open(os.path.join(app.root_path, "schema.sql")) as f:
       # Connect to the database, run the schema, and close the connection
       connection = sqlite3.connect(DATABASE)
       connection.executescript(f.read())
       connection.close()

setup()

@app.context_processor
def tag_lists():
   """Make the tag lists available in every template."""
   # every template can loop over CATEGORIES, OCCASIONS and SEASONS (for dropdowns and checkboxes)
   return {"CATEGORIES": CATEGORIES, "OCCASIONS": OCCASIONS, "SEASONS": SEASONS}

# accounts functions

@app.route("/register", methods=["GET", "POST"])
def register():
    # checks that user submitted sign-up form
    if request.method == "POST":
        # .strip() removes extra spaces at start and end
        # reads each form field
        # "" is default, so missing field is treated as empty
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        confirmation = request.form.get("confirmation", "")
        question = request.form.get("question", "").strip()
        # stores answer in lowercase to make case insensitive
        answer = request.form.get("answer", "").strip().lower()
        # checks that all fields were completed
        if not username or not password or not question or not answer:
            flash("Please complete every field.")
        elif password != confirmation:
            flash("Passwords don't match.")
        # checks that no one else already has the username
        elif db_execute("SELECT id FROM users WHERE username = ?", username):
            flash("That username is taken.")
        # else, creates the account, saving the new user
        else:
            user_id = db_execute(
                "INSERT INTO users (username, hash, security_question, security_answer_hash) "
                "VALUES (?, ?, ?, ?)",
                username, generate_password_hash(password, method=HASH_METHOD), question, generate_password_hash(answer, method=HASH_METHOD)
            )
            # logs teh user in by remembering who they are in teh session
            session["user_id"] = user_id
            session["username"] = username
            # sends user to upload page so they can start adding clothes
            flash("Welcome to CloSet50! Start by uploading some clothes.")
            return redirect("/upload")
        return render_template("register.html")
    return render_template("register.html")

@app.route("/login", methods=["GET", "POST"])
def login():
    # forgets any user who was logged in before; a new login starts fresh
    session.clear()
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        # looks up the username in database
        rows = db_execute("SELECT * FROM users WHERE username = ?", username)
        # login fails if username doesn't exist (has no matching row) or the password is wrong
        # check_password_hash compares the typed password w/ stored hash
        if len(rows) != 1 or not check_password_hash(rows[0]["hash"], request.form.get("password", "")):
            flash("Invalid username or password.")
            return render_template("login.html")
        # remember who the user is in teh session
        session["user_id"] = rows[0]["id"]
        session["username"] = rows[0]["username"]
        # send them to their closet (home page)
        return redirect("/")
    return render_template("login.html")

@app.route("/logout")
def logout():
    session.clear()
    return redirect ("/login")

@app.route("/reset", methods=["GET", "POST"])
def reset():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        rows = db_execute("SELECT * FROM users WHERE username = ?", username)
        if not rows:
            flash("No account with that username.")
            return render_template("reset.html")
        user = rows[0]
        # the form only had a username and no answer field yet --> show page again with this user's security question
        if "answer" not in request.form:
            return render_template("reset.html", username=username, question=user["security_question"])
        # the answer is turned to lowercase because it's case insensitive 
        answer = request.form.get("answer", "").strip().lower()
        password = request.form.get("password", "")
        # check that the answer equals the stored hash
        if not check_password_hash(user["security_answer_hash"], answer):
            flash("That answer doesn't match.")
        # make sure a new password was typed the same way
        elif not password or password != request.form.get("confirmation"):
            flash("New passwords must match.")
        # saves the new password for this user
        else:
            db_execute("UPDATE users SET hash = ? WHERE id = ?", generate_password_hash(password, method=HASH_METHOD), user["id"])
            flash("Password reset. You can log in now.")
            return redirect("/login")
        return render_template("reset.html", username=username, question=user["security_question"])
    return render_template("reset.html")

# closet view functions
@app.route("/")
@login_required
def closet():
   """Show every item in a grid, with optional filters from the URL (?category=top&season=summer)."""
   # Read the filters from the URL query string, then filter the items accordingly
   # The filter dropdowns in closet.html are a GET form, so the choices appear in the URL
   category = request.args.get("category", "")
   occasion = request.args.get("occasion", "")
   season = request.args.get("season", "")
   # Get all of this user's items, sorted so tops are together, bottoms are together
   items = db_execute("SELECT * FROM items WHERE user_id = ? ORDER BY category, name", session["user_id"])
   if category:
       items = [i for i in items if i["category"] == category]
   # occasion and season are stored as comma-separated strings in the database, so split them into lists to check for matches
   if occasion:
       items = [i for i in items if occasion in i["occasions"].split(",")]
   if season:
       items = [i for i in items if season in i["seasons"].split(",")]

   # Render the closet.html template with the filtered items and the current filter values
   return render_template("closet.html", items=items, category=category, occasion=occasion, season=season)

def read_item_form():
   """Read the tag fields shared by the upload and edit forms. Returns (data, error)."""
   # Read the form fields and validate them. Return a dict of the values, and an error message (or None).
   data = {
       "name": request.form.get("name", "").strip(),
       "category": request.form.get("category", ""),
       "subtype": request.form.get("subtype", ""),
       # Colors are lowercased so "Navy" and "navy" are treated the same.
       "color": request.form.get("color", "").strip().lower(),
       # Occasions and Seasons are stored as comma-separated strings in the database, so we join the list of selected values into a string.
       "occasions": ",".join(o for o in request.form.getlist("occasions") if o in OCCASIONS),
       "seasons": ",".join(s for s in request.form.getlist("seasons") if s in SEASONS),
   }
   # Validate the fields and return an error message if something is missing or invalid.
   if not data["name"]:
       return data, "Give the item a name."
   if data["category"] not in CATEGORIES:
       return data, "Choose a clothing type."
   # If the category has subtypes, make sure the user picked one of them. If it doesn't have subtypes, clear the subtype field.
   if CATEGORIES[data["category"]] and data["subtype"] not in CATEGORIES[data["category"]]:
       return data, "Choose a style for this clothing type."
   if not CATEGORIES[data["category"]]:
       data["subtype"] = ""
   if not data["occasions"]:
       return data, "Choose at least one occasion."
   if not data["seasons"]:
       return data, "Choose at least one season."
   return data, None

@app.route("/upload", methods=["GET", "POST"])
@login_required
def upload():
   # Read the form fields, validate them, save the image, and add the item to the database.
   if request.method == "POST":
       data, error = read_item_form()
       photo = request.files.get("photo")
       # Validate the photo: make sure a file was uploaded and that it has an allowed extension (jpg or png). If not, show an error message.
       if not photo or photo.filename == "":
           error = "Choose a photo to upload."
       elif photo.filename.rsplit(".", 1)[-1].lower() not in ALLOWED_EXTENSIONS:
           error = "Photos must be .png or .jpg files."
       # If there's an error, show the form again with the submitted values and the error message.
       if error:
           flash(error)
           return render_template("item_form.html", item=data, editing=False)

       # Give the file a random unique name so two uploads never collide
       # consulted https://stackoverflow.com/questions/22892120/how-to-generate-unique-file-name-in-python
       # uuid.uuid4() generates a random UUID, and .hex turns it into a string of hex digits. We add ".png" so the file is always saved as a PNG.
       filename = uuid.uuid4().hex + ".png"
       try:
           save_image(photo, os.path.join(UPLOAD_FOLDER, filename), request.form.get("remove_bg") == "on")
       except Exception:
           flash("Sorry, that image couldn't be opened.")
           return render_template("item_form.html", item=data, editing=False)


       # Add the item to the database and redirect to the closet (or back to the upload form if they want to add another)
       db_execute(
           "INSERT INTO items (user_id, name, category, subtype, color, occasions, seasons, image) "
           "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
           session["user_id"], data["name"], data["category"], data["subtype"], data["color"],
           data["occasions"], data["seasons"], filename)
       # Show a message confirming the item was added, then redirect to the closet or back to the upload form if they want to add another.
       flash(f"Added {data['name']} to your closet!")
       return redirect("/upload" if request.form.get("another") else "/")
   # If GET, just show the empty form.
   return render_template("item_form.html", item={}, editing=False)

def get_item(item_id):
   """Return one of the logged-in user's items, or None."""
   # Return the item with the given id, but only if it belongs to the logged-in user. Otherwise return None.
   rows = db_execute("SELECT * FROM items WHERE id = ? AND user_id = ?", item_id, session["user_id"])
   return rows[0] if rows else None

@app.route("/edit/<int:item_id>", methods=["GET", "POST"])
@login_required
def edit(item_id):
   # Show the edit form for an item, or process the submitted form to update it in the database.
   item = get_item(item_id)
   # If the item doesn't exist (or doesn't belong to this user), redirect to the closet.
   if not item:
       return redirect("/")
   # If POST, read the form fields, validate them, and update the item in the database.
   if request.method == "POST":
       data, error = read_item_form()
       if error:
           # If there's an error, show the form again with the submitted values and the error message.
           flash(error)
           data["id"], data["image"] = item["id"], item["image"]
           return render_template("item_form.html", item=data, editing=True)
       # Update the item in the database and redirect to the closet.
       db_execute(
           "UPDATE items SET name = ?, category = ?, subtype = ?, color = ?, occasions = ?, seasons = ? "
           "WHERE id = ?",
           data["name"], data["category"], data["subtype"], data["color"],
           data["occasions"], data["seasons"], item_id)
       flash("Item updated.")
       return redirect("/")
   # If GET, show the form with the item's current values filled in.
   return render_template("item_form.html", item=item, editing=True)

@app.route("/delete/<int:item_id>", methods=["POST"])
@login_required
def delete(item_id):
   # Delete an item from the database and remove its image file. Only the logged-in user can delete their own items.
   item = get_item(item_id)
   if item:
       # Delete the item from the database and remove its image file. Also delete any outfit_items that reference it.
       db_execute("DELETE FROM outfit_items WHERE item_id = ?", item_id)
       db_execute("DELETE FROM items WHERE id = ?", item_id)
       # Remove the image file, but ignore errors if it doesn't exist (maybe they deleted it manually).
       try:
           os.remove(os.path.join(UPLOAD_FOLDER, item["image"]))
       except OSError:
           pass
       flash(f"Removed {item['name']}.")
   # return to closet view
   return redirect("/")


# outfit generator functions

@app.route("/generate", methods=["GET", "POST"])
@login_required
def generate():
    # 
    if request.method == "GET":
        return render_template("generate.html", form={})
    # reads the user's choices into a dictionary after they submitted the form so the page can show them again w/ the result
    form = {
        "occasion": request.form.get("occasion", ""),
        "season": request.form.get("season", ""),
        "temp": request.form.get("temp", "").strip(),
        "city": request.form.get("city", "").strip(),
    }
    # if there's no tempearature, sets temp as None
    temp = None
    # if the user types a temperature
    if form["temp"]:
        # checks that the user entered a number
        try:
            temp = int(float(form["temp"]))
        except ValueError:
            flash("temperature must be a number.")
            return render_template("generate.html", form=form)
    # if the user didn't enter a temp but typed a city, looks up the weather today in that city
    elif form["city"]:
        # get_temperature returns None if the city wasn't found or error occured
        temp = get_temperature(form["city"])
        if temp is None:
            flash(f"Couldn't get the weather for \"{form['city']}\". Try typing the temperature instead.")
            return render_template("generate.html", form=form)
        # show the looked-up temperatuer in the form's temeprature box
        form["temp"] = str(temp)
        
    if temp is not None:
        # temperature decides which seasons to use, which jacket is needed, and whether the bottoms should be shorts
        seasons, jacket, shorts_only = weather_rules(temp)
    else:
        # if there's no temperature, use the season the user picked 
        seasons = [form["season"]] if form["season"] else []
        # winter requires a thick jacket
        jacket = "thick" if form["season"] == "winter" else None
        shorts_only = False
    
    # get every clothing item that belongs to the logged in user
    items = db_execute("SELECT * FROM items WHERE user_id = ?", session["user_id"])
    # randomly builds an outfit that fits the rules
    # outfit is the list of chosen items, and missing lists anything the closet doesn't have
    outfit, missing = generate_outfit(items, form["occasion"], seasons, jacket, shorts_only)

    return render_template("generate.html", form=form, outfit=outfit, missing=missing, temp=temp, seasons=seasons, jacket=jacket)

@app.route("/build", methods=["GET", "POST"])
@login_required
def build():
    # reads id of the outfit to edit
    outfit_id = request.values.get("outfit", type=int)
    outfit = None
    # looks up that outfit if it belongs to logged in user
    if outfit_id:
        rows = db_execute("SELECT * FROM outfits WHERE id = ? AND user_id = ?", outfit_id, session["user_id"])
        outfit = rows[0] if rows else None
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        # creates a set of the ids of every item this user owns
        my_item_ids = {i["id"] for i in db_execute("SELECT id FROM items WHERE user_id = ?", session["user_id"])}
        # reads the ids of the checked items
        # getlist() returns every checked box
        # keep only the ids that are numbers and belong to this user
        item_ids = [int(i) for i in request.form.getlist("item_ids") if i.isdigit() and int(i) in my_item_ids]
        if not name or not item_ids:
            flash("Give your outfit a name and pick at least one item.")
            return redirect(request.referrer or "/build")
        # editing a saved outfit by renaming it and clearing out its old items
        # the new list of items is added below
        if outfit:
            db_execute("UPDATE outfits SET name = ? WHERE id = ?", name, outfit["id"])
            db_execute("DELETE FROM outfit_items WHERE outfit_id = ?", outfit["id"])
            new_id = outfit["id"]
        # creates the new outfit and gets its id
        else:
            new_id = db_execute("INSERT INTO outfits (user_id, name) VALUES (?, ?)", session["user_id"], name)
        # links each chosen item to the outfit
        # each pairing is one row in teh outfit_items table
        for item_id in item_ids:
            db_execute("INSERT INTO outfit_items (outfit_id, item_id) VALUES (?, ?)", new_id, item_id)
        flash(f"Saved outfit \"{name}\".")
        return redirect("/outfits")
    # gets all the users clothes, grouped by type and sorted by name
    items = db_execute("SELECT * FROM items WHERE user_id = ? ORDER BY category, name", session["user_id"])
    selected = []
    # when editing an outfit, finds the items already in it so their boxes start checked
    if outfit:
        selected = [r["item_id"] for r in db_execute (
            "SELECT item_id FROM outfit_items WHERE outfit_id = ?", outfit["id"])]
    return render_template("build.html", items=items, outfit=outfit, selected=selected)

@app.route("/outfits")
@login_required
def outfits():
    # get all of this user's saved outfits, newest first
    saved = db_execute("SELECT * FROM outfits WHERE user_id = ? ORDER BY created DESC", session["user_id"])
    # loops through each outfit
    for outfit in saved:
        # gets the clothes in the outfit
        # outfit_items table only stores pairs of ids (outfit id, item id), so connects it to the items table to get each item's full details
        outfit["items"] = db_execute(
            "SELECT items.* FROM items JOIN outfit_items ON items.id = outfit_items.item_id "
            "WHERE outfit_items.outfit_id = ?", outfit["id"]
        )
        # looks up this outfit in the wear log, counts how many times it was worn, and finds the most recent date it was worn
        worn = db_execute("SELECT COUNT(*) AS n, MAX(worn_on) AS last FROM wear_log WHERE outfit_id = ?", outfit["id"])[0]
        # save both numbers on teh outfit; if never worn, n is 0 and last is None
        outfit["times_worn"], outfit["last_worn"] = worn["n"], worn["last"]
    return render_template("outfits.html", outfits=saved)

@app.route("/outfits/<int:outfit_id>/wear", methods=["POST"])
@login_required
def wear_outfit(outfit_id):
    if db_execute("SELECT id FROM outfits WHERE id = ? AND user_id = ?", outfit_id, session["user_id"]):
        # adds one row to the wear log
        # database fills in today's date 
        db_execute("INSERT INTO wear_log (user_id, outfit_id) VALUES (?, ?)", session["user_id"], outfit_id)
        flash("Logged as worn today.")
    return redirect("/outfits")

@app.route("/outfits/<int:outfit_id>/delete", methods=["POST"])
@login_required
def delete_outfit(outfit_id):
    if db_execute("SELECT id FROM outfits WHERE id = ? AND user_id = ?", outfit_id, session["user_id"]):
        # remove the links between this outfit and its pieces
        db_execute("DELETE FROM outfit_items WHERE outfit_id = ?", outfit_id)
        # remove outfit's history in the wear log
        db_execute("DELETE FROM wear_log WHERE outfit_id = ?", outfit_id)
        # remove the outfit itself
        db_execute("DELETE FROM outfits WHERE id = ?", outfit_id)
        flash("Outfit deleted.")
    return redirect("/outfits")

if __name__ == "__main__":
    app.run(debug=True)
