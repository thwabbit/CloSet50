# CloSet50
Sophie Li and Alice Ma

This is CloSet50, your new digital wardrobe: upload pictures of your clothes, tag them, and put together unique outfits suited for your occasion and preferences. Designed by fashionistas, for fashionistas, CloSet50 is your new way of revamping your wardrobe without spending a single penny. Our website takes the clothes that you already have and randomizs stylish outfits that are weather and occasion appropriate, so you'll have your outfits ready for school, a job interview, or your next date night. We built CloSet50 with Python + Flask, SQLite, and HTML/CSS/JavaScript with Jinja templates.

Video: https://www.youtube.com/watch?v=sNctVH1yTmE 

## Requirements
* Python 3.9 or newer
* Flask 3.x
* Pillow 10 or newer
* SQLite

## How to Run

1. **Unzip** the project folder.

2. **Open a terminal in that folder:**

4. **Install the libraries:**
   ```
   pip install -r requirements.txt
   ```
   On a Mac, if `pip` isn't found, use `pip3` instead.

5. **Start the app:**
   ```
   flask run
   ```

6. **Open the link it prints** (usually http://127.0.0.1:5000) and click **Sign up**.

**Optional: use a virtual environment.** Before step 3, run the commands below. 
```
python3 -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
```
## Configuration

- **Weather:** The outfit generator looks up the weather with the free Open-Meteo API (https://open-meteo.com). It doesn't need an API key or sign-up, but it does need an internet connection. If the lookup fails, you can type the temperature in yourself.
- **Database:** The SQLite database (`closet.db`) is created automatically the first time the app runs. There are no database settings to change.
- **`FLASK_APP`:** You don't need to set it. Flask finds `app.py` on its own.

## Using CloSet 50

### 1. Create an account

1. Click **Sign up** at the top right or **Create an account**.
2. Enter a username and a password, then type the password again to confirm it.
3. Choose a security question and type an answer. You'll use these to reset your password if you forget it.
4. Click **Sign up**. You're now logged in!

### 2. Add clothes to your closet

1. Click **Choose File** and pick a .jpg or .png photo of one piece of clothing. A preview appears.
2. Leave **Remove background** checked to cut the item out of its background. This works best when the photo is taken on a plain surface, like a bed, floor or wall.
3. Fill in the tags:
   - **Name:** for example, "Grey crewneck".
   - **Clothing type:** top, bottom, dress, shoes or outerwear.
   - **Style:** the choices change with the type. Tops can be long sleeves, short sleeves or tank top. Bottoms can be shorts, pants or skirt. Outerwear can be thick or light. Dresses and shoes have no style, so this box disappears for them.
   - **Color** (optional).
   - **Occasion:** pick one or more of casual, date, formal and athletic.
   - **Season:** pick one or more of spring, summer, fall and winter.
4. Click **Add to closet**. To keep adding items without leaving the page, click **Add & upload another** instead.

To test the outfit generator properly, add at least:
- two tops and two bottoms, including one pair of shorts
- one pair of shoes
- one light jacket and one thick jacket (outerwear)
- one dress (optional)

Tag them with a mix of occasions and seasons, including some summer items and some fall/winter items.


### 3. Browse your closet

1. Click **Closet** in the top menu. Every item appears in a grid with its photo and tags.
2. Use the three drop-downs above the grid to filter by clothing type, occasion or season. Click **Clear filters** to show everything again.
3. Click **Edit tags** under an item to change its name or tags. The photo stays the same.
4. Click **Remove** under an item to delete it. The browser asks you to confirm first.

### 4. Generate an outfit

Click **Generate** in the top menu. The generator picks clothes at random from the items that match your choices. It builds an outfit with either a top, a bottom, and shoes, or a dress and shoes. When it's cold, it also adds a jacket.

1. **By occasion and season:** choose an occasion (ex. Casual) and a season (ex. Summer), then click **Generate outfit**. Click **Shuffle** to get a different random combination.
2. **By today's weather:** leave the temperature empty and type a city (ex. `Boston`) in the city box. The app looks up today's high temperature for that city and applies the rules above. This needs an internet connection.
3. **When something is missing:** choose a combination your closet can't fill, such as Formal at 30°F without a thick jacket. Instead of an outfit, the app shows a message like "You're missing: a thick jacket".
4. **Save it:** under a generated outfit, type a name (ex. "Monday class") and click **Save outfit**.

### 5. Build an outfit yourself

1. Click **Build** in the top menu. Your clothes are grouped by type.
2. Click items to select them. Selected items get a colored border, and a preview of the outfit appears at the top.
3. Type a name and click **Save outfit**.

### 6. Manage saved outfits

Click **Outfits** in the top menu to see every outfit you've saved, newest first. For each outfit, you can:
- Click **Wore it today** to record that you wore it. The outfit then shows how many times you've worn it and the date you last wore it.
- Click **Edit** to change its name or the items in it.
- Click **Delete** to remove it. This doesn't delete the clothes from your closet.

If you remove a piece of clothing from your closet, it's also removed from any saved outfit that used it.

### 7. Log out and reset your password if needed

1. Click **Log out** at the top right.
2. On the login page, click **Forgot your password?**
3. Enter your username and click **Continue**. Your security question appears.
4. Type your answer and a new password twice, then click **Reset password**. 
5. Log in with the new password. Your clothes and outfits are still there.
