from flask import Flask, render_template, request, redirect, session
import sqlite3

app = Flask(__name__)
app.secret_key = "supersecretkey"

ADMIN_CODE = "2026"  # 4-digit admin secure code


# ----------------------------
# DATABASE INITIALIZATION
# ----------------------------
def init_db():
    conn = sqlite3.connect("students.db")
    cursor = conn.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS students (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT NOT NULL
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT NOT NULL,
            password TEXT NOT NULL,
            role TEXT NOT NULL
        )
    """)

    # Create default admin if not exists
    cursor.execute("SELECT * FROM users WHERE username='admin'")
    if not cursor.fetchone():
        cursor.execute(
            "INSERT INTO users (username, password, role) VALUES (?, ?, ?)",
            ("admin", "admin123", "admin")
        )

    conn.commit()
    conn.close()


init_db()


# ----------------------------
# LANDING PAGE
# ----------------------------
@app.route("/")
def home():
    return render_template("landing.html")


# ----------------------------
# STUDENT VIEW (NO LOGIN)
# ----------------------------
@app.route("/students")
def student_view():
    conn = sqlite3.connect("students.db")
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM students")
    students = cursor.fetchall()
    conn.close()

    return render_template("student_view.html", students=students)


# ----------------------------
# ADMIN SECURE CODE PAGE
# ----------------------------
@app.route("/admin_access", methods=["GET", "POST"])
def admin_access():
    if request.method == "POST":
        code = request.form["code"]

        if code == ADMIN_CODE:
            session["admin_verified"] = True
            return redirect("/admin_login")
        else:
            return "Invalid Admin Code"

    return render_template("admin_access.html")


# ----------------------------
# ADMIN LOGIN
# ----------------------------
@app.route("/admin_login", methods=["GET", "POST"])
def admin_login():

    if not session.get("admin_verified"):
        return redirect("/admin_access")

    if request.method == "POST":
        username = request.form["username"]
        password = request.form["password"]

        conn = sqlite3.connect("students.db")
        cursor = conn.cursor()
        cursor.execute(
            "SELECT * FROM users WHERE username=? AND password=? AND role='admin'",
            (username, password)
        )
        user = cursor.fetchone()
        conn.close()

        if user:
            session["user"] = user[1]
            session["role"] = "admin"
            session.pop("admin_verified", None)
            return redirect("/admin_dashboard")
        else:
            return "Invalid credentials"

    return render_template("admin_login.html")


# ----------------------------
# ADMIN DASHBOARD
# ----------------------------
@app.route("/admin_dashboard")
def admin_dashboard():
    if session.get("role") != "admin":
        return redirect("/admin_login")

    conn = sqlite3.connect("students.db")
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM students")
    students = cursor.fetchall()
    conn.close()

    return render_template("admin_dashboard.html", students=students)

# ----------------------------
# ADD STUDENT (ADMIN ONLY)
# ----------------------------
@app.route("/add", methods=["POST"])
def add_student():
    if session.get("role") != "admin":
        return "Access Denied"

    name = request.form["name"]
    email = request.form["email"]

    conn = sqlite3.connect("students.db")
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO students (name, email) VALUES (?, ?)",
        (name, email)
    )
    conn.commit()
    conn.close()

    return redirect("/admin_dashboard")


# ----------------------------
# DELETE STUDENT
# ----------------------------
@app.route("/delete/<int:id>")
def delete_student(id):
    if session.get("role") != "admin":
        return "Access Denied"

    conn = sqlite3.connect("students.db")
    cursor = conn.cursor()
    cursor.execute("DELETE FROM students WHERE id=?", (id,))
    conn.commit()
    conn.close()

    return redirect("/admin_dashboard")


# ----------------------------
# EDIT STUDENT
# ----------------------------
@app.route("/edit/<int:id>", methods=["GET", "POST"])
def edit_student(id):
    if session.get("role") != "admin":
        return "Access Denied"

    conn = sqlite3.connect("students.db")
    cursor = conn.cursor()

    if request.method == "POST":
        name = request.form["name"]
        email = request.form["email"]

        cursor.execute(
            "UPDATE students SET name=?, email=? WHERE id=?",
            (name, email, id)
        )
        conn.commit()
        conn.close()
        return redirect("/admin_dashboard")

    cursor.execute("SELECT * FROM students WHERE id=?", (id,))
    student = cursor.fetchone()
    conn.close()

    return render_template("edit.html", student=student)


# ----------------------------
# LOGOUT
# ----------------------------
@app.route("/logout")
def logout():
    session.clear()
    return redirect("/")
@app.route("/admin_register", methods=["GET", "POST"])
def admin_register():

    # Must pass secure code first
    if not session.get("admin_verified"):
        return redirect("/admin_access")

    if request.method == "POST":
        username = request.form["username"]
        password = request.form["password"]

        conn = sqlite3.connect("students.db")
        cursor = conn.cursor()

        cursor.execute("SELECT * FROM users WHERE username=?", (username,))
        if cursor.fetchone():
            conn.close()
            return "Username already exists"

        cursor.execute(
            "INSERT INTO users (username, password, role) VALUES (?, ?, ?)",
            (username, password, "admin")
        )

        conn.commit()
        conn.close()

        session.pop("admin_verified", None)
        return redirect("/admin_login")

    return render_template("admin_register.html")


# ----------------------------
# RUN SERVER
# ----------------------------
if __name__ == "__main__":
    app.run(debug=True)