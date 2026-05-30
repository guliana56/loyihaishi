from flask import Flask, render_template_string, request, redirect, session
import sqlite3
import os
from werkzeug.utils import secure_filename

app = Flask(__name__)
app.secret_key = "insta_gradient"

UPLOAD_FOLDER = "static/uploads"
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER


def db():
    conn = sqlite3.connect("data.db")
    c = conn.cursor()

    c.execute("""CREATE TABLE IF NOT EXISTS users(
        id INTEGER PRIMARY KEY,
        username TEXT,
        password TEXT
    )""")

    c.execute("""CREATE TABLE IF NOT EXISTS posts(
        id INTEGER PRIMARY KEY,
        user TEXT,
        text TEXT,
        media TEXT
    )""")

    c.execute("""CREATE TABLE IF NOT EXISTS likes(
        user TEXT,
        post_id INTEGER
    )""")

    c.execute("""CREATE TABLE IF NOT EXISTS comments(
        id INTEGER PRIMARY KEY,
        user TEXT,
        post_id INTEGER,
        text TEXT
    )""")

    conn.commit()
    return conn


HTML = """
<!DOCTYPE html>
<html>
<head>
<title>Instagram Neon Pro</title>

<style>

/* 🌈 BACKGROUND GRADIENT */
body{
    margin:0;
    font-family:Arial;
    background:linear-gradient(135deg,#ff00cc,#3333ff,#00ffcc);
    min-height:100vh;
}

/* NAV */
.nav{
    background:rgba(255,255,255,0.9);
    backdrop-filter:blur(10px);
    display:flex;
    justify-content:space-between;
    padding:12px 20px;
    position:sticky;
    top:0;
    box-shadow:0 5px 20px rgba(0,0,0,0.2);
}

.logo{
    font-size:22px;
    font-weight:bold;
    background:linear-gradient(90deg,#ff00cc,#3333ff);
    -webkit-background-clip:text;
    -webkit-text-fill-color:transparent;
}

/* SEARCH */
.search input{
    width:250px;
    padding:8px;
    border-radius:20px;
    border:1px solid #ddd;
}

/* CONTAINER */
.container{
    width:430px;
    margin:20px auto;
}

/* CARD */
.card{
    background:rgba(255,255,255,0.95);
    border-radius:15px;
    margin-bottom:15px;
    box-shadow:0 8px 25px rgba(0,0,0,0.3);
    overflow:hidden;
    transition:0.3s;
}
.card:hover{
    transform:scale(1.02);
}

/* POST */
.post-user{
    padding:10px;
    font-weight:bold;
    color:#333;
}

.post-text{
    padding:10px;
}

/* MEDIA */
img,video{
    width:100%;
}

/* BUTTONS */
.actions{
    padding:10px;
}

.like{
    color:#ff0055;
    font-weight:bold;
    cursor:pointer;
}

/* COMMENT */
.comment{
    font-size:13px;
    padding:3px 10px;
    color:#444;
}

/* INPUT */
input{
    width:100%;
    padding:10px;
    margin:5px 0;
    border-radius:10px;
    border:1px solid #ccc;
}

button{
    width:100%;
    padding:10px;
    border:none;
    border-radius:10px;
    background:linear-gradient(90deg,#ff00cc,#3333ff);
    color:white;
    cursor:pointer;
}

.box{
    background:white;
    padding:15px;
    border-radius:15px;
    margin-bottom:15px;
    box-shadow:0 5px 20px rgba(0,0,0,0.2);
}
</style>

</head>

<body>

<div class="nav">
<div class="logo">NEON INSTAGRAM</div>

<form class="search" method="get" action="/search">
<input name="q" placeholder="Search...">
</form>

<div>
{% if session.get('user') %}
<b>{{session['user']}}</b> | <a href="/logout">Logout</a>
{% endif %}
</div>
</div>

<div class="container">

{% if not session.get('user') %}

<div class="box">
<h3>Login</h3>
<form method="post" action="/login">
<input name="username">
<input name="password" type="password">
<button>Login</button>
</form>

<h3>Register</h3>
<form method="post" action="/register">
<input name="username">
<input name="password" type="password">
<button>Register</button>
</form>
</div>

{% else %}

<div class="box">
<form method="post" action="/post" enctype="multipart/form-data">
<input name="text" placeholder="Write something...">
<input type="file" name="media">
<button>Upload</button>
</form>
</div>

{% endif %}

{% for p in posts %}

<div class="card">

<div class="post-user">🔥 @{{p['user']}}</div>
<div class="post-text">{{p['text']}}</div>

{% if p['media'] %}
{% if p['media'].endswith('.mp4') %}
<video controls>
<source src="/static/uploads/{{p['media']}}">
</video>
{% else %}
<img src="/static/uploads/{{p['media']}}">
{% endif %}
{% endif %}

<div class="actions">
<a class="like" href="/like/{{p['id']}}">
❤️ {{p['likes']}}
</a>
</div>

<form method="post" action="/comment/{{p['id']}}">
<input name="text" placeholder="comment...">
<button>Send</button>
</form>

{% for c in p['comments'] %}
<div class="comment">💬 {{c}}</div>
{% endfor %}

</div>

{% endfor %}

</div>

</body>
</html>
"""


@app.route("/")
def home():
    conn = db()

    posts_raw = conn.execute("SELECT * FROM posts ORDER BY id DESC").fetchall()

    posts = []
    for p in posts_raw:
        likes = conn.execute("SELECT COUNT(*) FROM likes WHERE post_id=?", (p[0],)).fetchone()[0]
        comments = conn.execute("SELECT user,text FROM comments WHERE post_id=?", (p[0],)).fetchall()

        posts.append({
            "id": p[0],
            "user": p[1],
            "text": p[2],
            "media": p[3],
            "likes": likes,
            "comments": [f"{c[0]}: {c[1]}" for c in comments]
        })

    conn.close()
    return render_template_string(HTML, posts=posts)


@app.route("/register", methods=["POST"])
def register():
    u = request.form["username"]
    p = request.form["password"]

    conn = db()
    conn.execute("INSERT INTO users(username,password) VALUES(?,?)", (u,p))
    conn.commit()
    conn.close()

    session["user"] = u
    return redirect("/")


@app.route("/login", methods=["POST"])
def login():
    u = request.form["username"]
    p = request.form["password"]

    conn = db()
    user = conn.execute("SELECT * FROM users WHERE username=? AND password=?", (u,p)).fetchone()
    conn.close()

    if user:
        session["user"] = u

    return redirect("/")


@app.route("/logout")
def logout():
    session.clear()
    return redirect("/")


@app.route("/post", methods=["POST"])
def post():
    if "user" not in session:
        return redirect("/")

    text = request.form["text"]
    file = request.files["media"]

    filename = ""
    if file:
        filename = secure_filename(file.filename)
        file.save(os.path.join(app.config["UPLOAD_FOLDER"], filename))

    conn = db()
    conn.execute("INSERT INTO posts(user,text,media) VALUES(?,?,?)",
                 (session["user"], text, filename))
    conn.commit()
    conn.close()

    return redirect("/")


@app.route("/like/<int:id>")
def like(id):
    if "user" not in session:
        return redirect("/")

    conn = db()
    u = session["user"]

    exist = conn.execute("SELECT * FROM likes WHERE user=? AND post_id=?", (u,id)).fetchone()

    if exist:
        conn.execute("DELETE FROM likes WHERE user=? AND post_id=?", (u,id))
    else:
        conn.execute("INSERT INTO likes(user,post_id) VALUES(?,?)", (u,id))

    conn.commit()
    conn.close()

    return redirect("/")


@app.route("/comment/<int:id>", methods=["POST"])
def comment(id):
    if "user" not in session:
        return redirect("/")

    text = request.form["text"]

    conn = db()
    conn.execute("INSERT INTO comments(user,post_id,text) VALUES(?,?,?)",
                 (session["user"], id, text))
    conn.commit()
    conn.close()

    return redirect("/")


@app.route("/search")
def search():
    q = request.args.get("q","")

    conn = db()

    posts_raw = conn.execute("""
        SELECT * FROM posts
        WHERE user LIKE ? OR text LIKE ?
        ORDER BY id DESC
    """, ("%"+q+"%", "%"+q+"%")).fetchall()

    posts = []
    for p in posts_raw:
        likes = conn.execute("SELECT COUNT(*) FROM likes WHERE post_id=?", (p[0],)).fetchone()[0]
        comments = conn.execute("SELECT user,text FROM comments WHERE post_id=?", (p[0],)).fetchall()

        posts.append({
            "id": p[0],
            "user": p[1],
            "text": p[2],
            "media": p[3],
            "likes": likes,
            "comments": [f"{c[0]}: {c[1]}" for c in comments]
        })

    conn.close()
    return render_template_string(HTML, posts=posts)


if __name__ == "__main__":
    app.run(debug=True)