from flask import Flask, render_template, request, redirect, session
import sqlite3
from datetime import datetime, timedelta

app = Flask(__name__)
app.secret_key = "secret123"

def get_db():
    return sqlite3.connect("library.db")

# ---------- CREATE TABLES ----------
def create_tables():
    conn = get_db()

    conn.execute("CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY, username TEXT, password TEXT)")
    conn.execute("CREATE TABLE IF NOT EXISTS books(id INTEGER PRIMARY KEY, title TEXT, author TEXT)")
    conn.execute("CREATE TABLE IF NOT EXISTS members(id INTEGER PRIMARY KEY, name TEXT)")
    conn.execute("""CREATE TABLE IF NOT EXISTS issued(
        id INTEGER PRIMARY KEY,
        book_id INTEGER,
        member_id INTEGER,
        issue_date TEXT,
        due_date TEXT,
        status TEXT
    )""")

    conn.commit()
    conn.close()

create_tables()

# ---------- DEFAULT USER ----------
def add_user():
    conn = get_db()
    if not conn.execute("SELECT * FROM users WHERE username='admin'").fetchone():
        conn.execute("INSERT INTO users VALUES(NULL,'admin','123')")
        conn.commit()
    conn.close()

add_user()

# ---------- LOGIN ----------
@app.route("/", methods=["GET","POST"])
def login():
    if request.method == "POST":
        u = request.form["username"]
        p = request.form["password"]

        conn = get_db()
        user = conn.execute("SELECT * FROM users WHERE username=? AND password=?", (u,p)).fetchone()
        conn.close()

        if user:
            session["user"] = u
            return redirect("/dashboard")

    return render_template("login.html")

# ---------- DASHBOARD ----------
@app.route("/dashboard")
def dashboard():
    if "user" not in session:
        return redirect("/")

    conn = get_db()

    books = conn.execute("SELECT * FROM books").fetchall()
    members = conn.execute("SELECT * FROM members").fetchall()

    issued = conn.execute("""
    SELECT issued.id, books.title, members.name, issue_date, due_date, status
    FROM issued
    LEFT JOIN books ON books.id = issued.book_id
    LEFT JOIN members ON members.id = issued.member_id
    """).fetchall()

    total_books = len(books)
    borrowed = len([i for i in issued if i[5] == "Borrowed"])

    conn.close()

    return render_template("dashboard.html",
                           books=books,
                           members=members,
                           issued=issued,
                           total_books=total_books,
                           borrowed=borrowed)

# ---------- ADD BOOK ----------
@app.route("/add_book", methods=["POST"])
def add_book():
    conn = get_db()
    conn.execute("INSERT INTO books VALUES(NULL,?,?)",
                 (request.form["title"], request.form["author"]))
    conn.commit()
    conn.close()
    return redirect("/dashboard")

# ---------- ADD MEMBER ----------
@app.route("/add_member", methods=["POST"])
def add_member():
    conn = get_db()
    conn.execute("INSERT INTO members VALUES(NULL,?)",
                 (request.form["name"],))
    conn.commit()
    conn.close()
    return redirect("/dashboard")

# ---------- ISSUE ----------
@app.route("/issue", methods=["POST"])
def issue():
    book_id = request.form["book_id"]
    member_id = request.form["member_id"]

    issue_date = datetime.now()
    due_date = issue_date + timedelta(days=7)

    conn = get_db()
    conn.execute("INSERT INTO issued VALUES(NULL,?,?,?,?,?)",
                 (book_id, member_id, issue_date, due_date, "Borrowed"))
    conn.commit()
    conn.close()

    return redirect("/dashboard")

# ---------- RETURN ----------
@app.route("/return/<int:id>")
def return_book(id):
    conn = get_db()
    conn.execute("UPDATE issued SET status='Returned' WHERE id=?", (id,))
    conn.commit()
    conn.close()
    return redirect("/dashboard")

# ---------- REPORT ----------
@app.route("/report")
def report():
    if "user" not in session:
        return redirect("/")

    conn = get_db()
    data = conn.execute("""
    SELECT issued.id, books.title, members.name, due_date, status
    FROM issued
    LEFT JOIN books ON books.id = issued.book_id
    LEFT JOIN members ON members.id = issued.member_id
    """).fetchall()
    conn.close()

    today = datetime.now()
    overdue = []

    for d in data:
        if d[3] and d[4] == "Borrowed":
            try:
                due = datetime.strptime(d[3], "%Y-%m-%d %H:%M:%S.%f")
            except:
                due = datetime.strptime(d[3], "%Y-%m-%d %H:%M:%S")

            if due < today:
                days = (today - due).days
                fine = days * 5
                overdue.append((d, days, fine))

    return render_template("report.html", overdue=overdue)

# ---------- LOGOUT ----------
@app.route("/logout")
def logout():
    session.pop("user", None)
    return redirect("/")

if __name__ == "__main__":
    app.run(debug=True)