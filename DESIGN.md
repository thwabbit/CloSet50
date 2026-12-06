## Overview

CloSet50 is a Flask web app. When a user visits a page, Flask runs the matching Python function in app.py. That function reads from or writes to the SQLite database, uses helper functions for anything more involved (like images, weather or outfit rules), and fills in a Jinja HTML template that's sent back to the browser. The browser then loads our CSS and JavaScript to style the page and make parts of it interactive.

![Diagram](closet50-diagram.jpeg)

Main Files/Components: 
* app.py: All the routes (pages) of the site: accounts, the closet, uploading, editing and deleting items, the outfit generator, the outfit builder, and saved outfits with the wear log. 
* helpers.py: Logic that the routes share or that's too involved to keep in a route: the login_required decorator, saving and shrinking photos (save_image), background removal (remove_background), the weather lookup (get_temperature) and rules (weather_rules), and the outfit generator (matches, generate_outfit). It also defines the fixed tag lists: CATEGORIES, OCCASIONS and SEASONS
* schema.sql: The database's structure: five tables, created automatically by setup()
* closet.db: The SQLite database file itself. It's created on first run
* templates/: The HTML pages, written with Jinja
* static/styles.css: All of the site's styling
* static/script.js: Small interactive features that work without reloading the page 
* static/uploads/: Users' clothing photos, saved as PNGs with random names.
* Requirements.txt: The two libraries to install: Flask and Pillow 

## Key Design Decisions

1. Choice of language/framework 
* We built CloSet50 with Python and Flask on the back end, SQLite for the database, and HTML, CSS and a small amount of JavaScript with Jinja templates on the front end.
* Alternatives that we looked into when we decided to make a web app included a JavaScript framework like React with a separate API, Django instead of Flask, or a database server like PostgreSQL.
* We decided to use our current framework because we already were somewhat familiar with Flask and Jinja from the Finance problem set, so we could spend our time on CloSet50's features instead of learning a whole new framework. SQLite keeps the whole database in one file (closet.db) with no server to install. Our setup() function creates the tables from schema.sql automatically, so anyone can run the project with just flask run. We wrote our own small db_execute function with Python's built-in sqlite3 module instead of using the CS50 library, so the only libraries to install are Flask and Pillow.
* Tradeoffs: SQLite and the local static/uploads folder right now work fine for one computer, but they would need to be replaced (for example with a hosted database and cloud file storage) to put the site online for many users.
2. Removing backgrounds with a "paint bucket" fill instead of AI
* When the "Remove background" box is ticked, remove_background in helpers.py uses Pillow's ImageDraw.floodfill to start at each corner of the photo and turn similar-coloured, connected pixels transparent. Photos are saved as PNGs so the transparency is kept. 
* Alternatives included the rembg library, which uses an AI model, or a paid service like the remove.bg API. We decided against them because rembg is a large install that downloads a big model and is slow to run. The paid APIs need an account and an API key. The paint bucket needs only Pillow, runs instantly and is short enough that we understand every line.
* The tradeoff was that the remove background option only works well on photos taken on a plain background, so the upload form tells users to do that. It struggles with cluttered or patterned backgrounds, can erase clothing that's the same colour as the background, and can't reach background enclosed by the clothing, like the gap between straps. We made it an optional checkbox so users can keep the original photo when the result isn't good.
3. Storing tags as text, but outfits in a joining table
* Each item's occasions and seasons are stored as one comma-separated string, like "casual,date". Outfits use a separate joining table, outfit_items, with one row per item in an outfit.
* The alternative would be a separate table for tags as well, with one row per item per tag, or storing an outfit's item ids as a comma-separated string too.
* We decided to use our method because tags come from a small fixed list and we only ever need to check whether an item has a tag, which .split(",") does correctly. That kept the schema and queries simple. Outfits are different: one outfit has many items, and one item can be in many outfits. A joining table lets us get an outfit's items with a single JOIN, and remove an item from every outfit with a single DELETE when it's deleted from the closet.
* The tradeoff is that closet() loads all of a user's items and filters them in Python. This means we always load the whole closet even when the user only wants a few items, but we figured that a personal closet has at most a few hundred items, so it's still instant for most users.

## Challenge

The app started fine on Sophie's laptop, but submitting the "Create Account" form crashed with an application error. The same code worked on Alice's computer, so we knew the bug was specific to my local environment, not our logic. The traceback in Sophie's terminal pointed to the call to generate_password_hash. We asked an AI assistant about the error, and it suggested checking which Python my virtual environment was using. We ran python3 –version and got that Sophie was using version 3.9.6. That Python is built against LibreSSL instead of OpenSSL, so hashlib.scrypt doesn't exist. Newer versions of Werkzeug (3.0+) use scrypt by default in generate_password_hash, so the function failed as soon as a user tried to register. We had 2 choices: either download a newer version of Python locally, or change the code so that it would work with earlier versions of Python, and we chose the latter because it meant our project would work for more users, especially users on a default Mac setup. So, Sophie added method="pbkdf2" to the hashing method in the code so that it’s compatible with earlier versions of python, and this solved our problem. 

## Looking Back

* If we had started over, we would have included a color theory aspect of our program, which would create outfits that had colors that worked well with each other. That means that we would not generate solely random outfits as we do now, but rather take into account the color combinations as well.
* If we had more time, we could improve the background removal function. Right now, the background removal function only works well when the pictures are taken with the clothes on a very plain background. Any inconsistencies in the background, such as color differences, can impact the cutout of the clothing. Another thing we could add if we had more time is including AI in our program so that when users take pictures of their clothing that may originally be imperfect (i.e., their clothes are not perfectly flat but slightly folded or wrinkled), the AI will transform that picture into a picture of the clothing that’s wrinkle-free and much easier to view.

## AI Disclosure

We used Claude to help us with debugging and writing a couple of features that we included in our program. The substantially AI-generated parts of our project include the HTML files, the CSS file, script.js, and the schema.sql file, as well as a couple of functions.
1. One example of our use of AI is with the get_temperature function. We asked the AI to help us write a function that would find the daily temperature in the user’s city that they input using an API. The AI gave back the function, and we tested it, and it ended up working well, so we used it as-is. 
2. Another example of our use of AI is with generating the CSS file for styling and layout. We sent the chatbot the rest of our code and provided the color scheme we wanted, and  asked it to make an aesthetically pleasing layout for our website. We tested out the new layout of the website that the AI gave back to us, and we liked how it looked, so we ended up using it as-is.
