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

# database helpers functions

# accounts functions

# closet view functions

# outfit generator functions

# building and saving outfits functions