from models.image_matcher import compare_images
from models.matcher import semantic_similarity
import os
import sqlite3
from flask import Flask, render_template, request, redirect, session, flash

app = Flask(__name__)
app.secret_key = "secret123"

UPLOAD_FOLDER = "static/uploads"
app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER


# ---------------- HOME ----------------
@app.route("/")
def home():
    return render_template("index.html")


# ---------------- REPORT LOST ----------------
@app.route("/report_lost", methods=["GET","POST"])
def report_lost():

    if "user_id" not in session:
        return redirect("/login")

    if request.method == "POST":

        item_name = request.form["item_name"]
        description = request.form["description"].lower()
        location = request.form["location"]
        date = request.form["date"]
        image = request.files["image"]

        image_path = None
        if image and image.filename != "":
            image_path = os.path.join(app.config["UPLOAD_FOLDER"], image.filename)
            image.save(image_path)

        conn = sqlite3.connect("database/database.db")
        cursor = conn.cursor()

        cursor.execute("""
        INSERT INTO lost_items (user_id, item_name, description, location, date, image_path)
        VALUES (?, ?, ?, ?, ?, ?)
        """, (session["user_id"], item_name, description, location, date, image_path))

        conn.commit()
        conn.close()

        flash("Lost item reported successfully!", "success")
        return redirect("/dashboard")

    return render_template("report_lost.html")


# ---------------- VIEW LOST ----------------
@app.route("/view_lost")
def view_lost():
    conn = sqlite3.connect("database/database.db")
    cursor = conn.cursor()

    cursor.execute("SELECT * FROM lost_items")
    items = cursor.fetchall()

    conn.close()
    return render_template("view_lost.html", items=items)


# ---------------- VIEW FOUND ----------------
@app.route("/view_found")
def view_found():
    conn = sqlite3.connect("database/database.db")
    cursor = conn.cursor()

    cursor.execute("SELECT * FROM found_items")
    items = cursor.fetchall()

    conn.close()
    return render_template("view_found.html", items=items)


# ---------------- REPORT FOUND ----------------
@app.route("/report_found", methods=["GET","POST"])
def report_found():

    if "user_id" not in session:
        return redirect("/login")

    if request.method == "POST":

        item_name = request.form["item_name"]
        description = request.form["description"]
        location = request.form["location"]
        date = request.form["date"]
        image = request.files["image"]

        image_path = None
        if image and image.filename != "":
            image_path = os.path.join(app.config["UPLOAD_FOLDER"], image.filename)
            image.save(image_path)

        conn = sqlite3.connect("database/database.db")
        cursor = conn.cursor()

        # ✅ SAVE FOUND ITEM FIRST
        cursor.execute("""
        INSERT INTO found_items (user_id, item_name, description, location, date, image_path)
        VALUES (?, ?, ?, ?, ?, ?)
        """, (session["user_id"], item_name, description, location, date, image_path))

        found_item_id = cursor.lastrowid

        # ✅ GET LOST ITEMS
        cursor.execute("SELECT * FROM lost_items")
        lost_items = cursor.fetchall()

        matches = []

        for item in lost_items:

            lost_id = item[0]
            lost_description = item[3]
            lost_image = item[6]

            # TEXT SIMILARITY
            text_score = semantic_similarity(description.lower(), lost_description.lower())

            # IMAGE SIMILARITY
            image_score = 0
            if image_path and lost_image:
                img1 = image_path.replace("\\", "/")
                img2 = lost_image.replace("\\", "/")
                image_score = compare_images(img1, img2)

            # FINAL SCORE
            final_score = 0.7 * text_score + 0.3 * image_score

            matches.append((item, text_score, image_score, final_score))

            cursor.execute("""
            INSERT INTO matches (lost_item_id, found_item_id, text_score, image_score, final_score)
            VALUES (?, ?, ?, ?, ?)
            """, (lost_id, found_item_id, text_score, image_score, final_score))

        matches.sort(key=lambda x: x[3], reverse=True)

        conn.commit()
        conn.close()

        
        flash("Found item reported successfully!", "success")
        return render_template("report_found.html", matches=matches)

    return render_template("report_found.html", matches=[])


# ---------------- CLAIM ----------------
@app.route("/claim/<int:lost_id>/<int:found_id>/<float:score>")
def claim_item(lost_id, found_id, score):

    if "user_id" not in session:
        return redirect("/login")

    conn = sqlite3.connect("database/database.db")
    cursor = conn.cursor()

    # ✅ Prevent duplicate claim
    cursor.execute("""
    SELECT * FROM claims 
    WHERE lost_item_id=? AND found_item_id=? AND user_id=?
    """, (lost_id, found_id, session["user_id"]))

    if cursor.fetchone():
        conn.close()
        return "Already claimed"

    fraud_flag = 1 if score < 0.4 else 0

    # get owner of lost item
    cursor.execute("SELECT user_id FROM lost_items WHERE id=?", (lost_id,))
    lost_owner_id = cursor.fetchone()[0]

    # get finder of found item
    cursor.execute("SELECT user_id FROM found_items WHERE id=?", (found_id,))
    found_user_id = cursor.fetchone()[0]

    cursor.execute("""
    INSERT INTO claims (lost_item_id, found_item_id, user_id, similarity_score, fraud_flag, status)
    VALUES (?, ?, ?, ?, ?, ?)
    """, (lost_id, found_id, session["user_id"], score, fraud_flag, "pending"))

    conn.commit()
    conn.close()

    flash("Claim submitted successfully!", "success")
    return redirect("/dashboard")


# ---------------- ADMIN ----------------
@app.route("/admin")
def admin_dashboard():

    # 🔒 Restrict access
    if "role" not in session or session["role"] != "admin":
        return "Access Denied"

    conn = sqlite3.connect("database/database.db")
    cursor = conn.cursor()

    cursor.execute("""
    SELECT 
        claims.id,
        lost_items.item_name,
        found_items.item_name,
        users.name,
        claims.similarity_score,
        claims.fraud_flag,
        claims.status
    FROM claims

    LEFT JOIN lost_items 
    ON claims.lost_item_id = lost_items.id

    LEFT JOIN found_items 
    ON claims.found_item_id = found_items.id

    LEFT JOIN users 
    ON claims.user_id = users.id
    """)

    claims = cursor.fetchall()
    conn.close()

    return render_template("admin_dashboard.html", claims=claims)


# ---------------- APPROVE ----------------
@app.route("/approve/<int:claim_id>")
def approve_claim(claim_id):

    conn = sqlite3.connect("database/database.db")
    cursor = conn.cursor()

    cursor.execute("UPDATE claims SET status='approved' WHERE id=?", (claim_id,))

    conn.commit()
    conn.close()

    flash("Claim approved!", "success")
    return redirect("/admin")


# ---------------- REJECT ----------------
@app.route("/reject/<int:claim_id>")
def reject_claim(claim_id):

    conn = sqlite3.connect("database/database.db")
    cursor = conn.cursor()

    cursor.execute("UPDATE claims SET status='rejected' WHERE id=?", (claim_id,))

    conn.commit()
    conn.close()

    flash("Claim rejected!", "danger")
    return redirect("/admin")


# ---------------- REGISTER ----------------
@app.route("/register", methods=["GET","POST"])
def register():

    if request.method == "POST":

        name = request.form["name"]
        email = request.form["email"]
        password = request.form["password"]
        phone = request.form["phone"]

        # 🔥 DEFAULT ROLE
        role = "user"

        # 🔥 MAKE ADMIN (simple logic)
        if email == "admin@gmail.com":
            role = "admin"

        conn = sqlite3.connect("database/database.db")
        cursor = conn.cursor()

        cursor.execute("""
        INSERT INTO users (name, email, password, phone, role)
        VALUES (?, ?, ?, ?, ?)
        """, (name, email, password, phone, role))

        conn.commit()
        conn.close()

        return redirect("/login")

    return render_template("register.html")


# ---------------- LOGIN ----------------
@app.route("/login", methods=["GET","POST"])
def login():

    if request.method == "POST":

        email = request.form["email"]
        password = request.form["password"]

        conn = sqlite3.connect("database/database.db")
        cursor = conn.cursor()

        cursor.execute("""
        SELECT * FROM users WHERE email=? AND password=?
        """, (email, password))

        user = cursor.fetchone()
        conn.close()

        if user:
            # ✅ STORE SESSION DATA
            session["user_id"] = user[0]
            session["user_name"] = user[1]
            session["role"] = user[5]   # 🔥 IMPORTANT (role column)

            return redirect("/")
        else:
            return "Invalid credentials"

    return render_template("login.html")


# ---------------- LOGOUT ----------------
@app.route("/logout")
def logout():
    session.clear()
    return redirect("/login")

# ---------------- MT CLAIMS ----------------
@app.route("/my_claims")
def my_claims():

    if "user_id" not in session:
        return redirect("/login")

    conn = sqlite3.connect("database/database.db")
    cursor = conn.cursor()

    cursor.execute("""
    SELECT 
        claims.id,
        lost_items.item_name,
        users.name,
        users.phone,
        claims.status

    FROM claims

    JOIN lost_items 
    ON claims.lost_item_id = lost_items.id

    JOIN users 
    ON lost_items.user_id = users.id

    WHERE claims.found_item_id IN (
        SELECT id FROM found_items WHERE user_id=?
    )
    """, (session["user_id"],))

    data = cursor.fetchall()
    conn.close()

    return render_template("my_claims.html", data=data)

# ----------------DASHBOARD ----------------
@app.route("/dashboard")
def dashboard():

    if "user_id" not in session:
        return redirect("/login")

    conn = sqlite3.connect("database/database.db")
    cursor = conn.cursor()

    # 🔹 Get user's lost items
    cursor.execute("""
    SELECT * FROM lost_items WHERE user_id=?
    """, (session["user_id"],))
    lost_items = cursor.fetchall()

    dashboard_data = []

    # 🔹 For each lost item → get matches + claim info + finder contact
    for item in lost_items:

        cursor.execute("""
        SELECT 
            matches.*,
            found_items.item_name,
            found_items.description,
            found_items.image_path,
            claims.status,
            users.name,
            users.phone

        FROM matches

        JOIN found_items 
        ON matches.found_item_id = found_items.id

        LEFT JOIN claims 
        ON matches.lost_item_id = claims.lost_item_id 
        AND matches.found_item_id = claims.found_item_id

        LEFT JOIN users 
        ON found_items.user_id = users.id

        WHERE matches.lost_item_id=?
        """, (item[0],))

        matches = cursor.fetchall()

        dashboard_data.append((item, matches))

    conn.close()

    return render_template("dashboard.html", data=dashboard_data)


# ---------------- RUN ----------------
if __name__ == "__main__":
    app.run(debug=True)