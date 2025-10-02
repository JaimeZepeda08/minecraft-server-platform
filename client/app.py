from flask import Flask, render_template, redirect, url_for, request, session, flash
import requests
import os

app = Flask(__name__)
app.secret_key = "supersecretkey"

# Backend API URL (set via env var or default)
BACKEND_URL = os.environ.get("BACKEND_URL", "http://mc-api:8000")  # replace with your backend

# Simple login_required decorator
def login_required(f):
    from functools import wraps
    @wraps(f)
    def decorated(*args, **kwargs):
        if "user_id" not in session:
            return redirect(url_for("login"))
        return f(*args, **kwargs)
    return decorated


@app.route("/", methods=["GET"])
@login_required
def home():
    user_id = session["user_id"]
    # Fetch user info from backend
    resp = requests.get(f"{BACKEND_URL}/users")
    if resp.status_code != 200:
        flash("Failed to fetch users")
        return render_template("home.html", user=None, servers=[])

    users = resp.json()
    user = next((u for u in users if u["id"] == user_id), None)
    if not user:
        flash("User not found")
        return redirect(url_for("login"))

    # Fetch user's servers
    resp = requests.get(f"{BACKEND_URL}/users/{user_id}/servers")
    servers = resp.json() if resp.status_code == 200 else []

    return render_template("home.html", user=user, servers=servers)


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form["username"]
        password = request.form["password"]

        # Authenticate via backend
        resp = requests.get(f"{BACKEND_URL}/users")
        if resp.status_code != 200:
            flash("Backend unavailable")
            return render_template("login.html")

        users = resp.json()
        user = next((u for u in users if u["username"] == username and u["password"] == password), None)
        if user:
            session["user_id"] = user["id"]
            session["username"] = user["username"]
            return redirect(url_for("home"))
        else:
            flash("Invalid credentials")

    return render_template("login.html")


@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        data = {
            "username": request.form["username"],
            "email": request.form["email"],
            "password": request.form["password"],
            "tier_id": 1
        }
        resp = requests.post(f"{BACKEND_URL}/users", json=data)
        if resp.status_code == 201:
            user = resp.json()
            session["user_id"] = user["id"]
            session["username"] = user["username"]
            return redirect(url_for("home"))
        else:
            flash(resp.json().get("error", "Failed to register"))

    return render_template("login.html")


@app.route("/create_server", methods=["GET", "POST"])
@login_required
def create_server_page():
    if request.method == "POST":
        username = session.get("username")
        server_data = {
            "username": username,
            "server_name": request.form["server_name"],
            "seed": request.form.get("seed"),
            "game_mode": request.form.get("game_mode", "SURVIVAL"),
            "cheats_enabled": 1 if request.form.get("cheats_enabled") == "on" else 0

        }
        resp = requests.post(f"{BACKEND_URL}/server", json=server_data)
        if resp.status_code == 201:
            flash("Server created successfully")
        else:
            flash("Failed to create server")
        return redirect(url_for("home"))

    return render_template("create_server.html")


@app.route("/delete_server/<int:server_id>", methods=["POST"])
@login_required
def delete_server(server_id):
    username = session.get("username")
    resp = requests.delete(f"{BACKEND_URL}/server/{server_id}", json={"username": username})
    if resp.status_code == 200:
        flash("Server deleted successfully")
    else:
        flash("Failed to delete server")
    return redirect(url_for("home"))


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5001, debug=True)