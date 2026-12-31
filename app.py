import os, requests, smtplib
from email.message import EmailMessage
from itsdangerous import URLSafeTimedSerializer, BadData
from functools import wraps
from dotenv import load_dotenv
from flask import Flask, render_template as page, request, redirect, session, flash, jsonify, abort
from flask_sqlalchemy import SQLAlchemy
from flask_wtf import CSRFProtect
from werkzeug.security import generate_password_hash, check_password_hash

load_dotenv()
app = Flask(__name__, template_folder="frontend/templates", static_folder="frontend/static")
app.config.update(
    SECRET_KEY=os.getenv("SECRET_KEY") or os.urandom(32),
    SQLALCHEMY_DATABASE_URI=os.getenv("DATABASE_URL", "sqlite:///studio.db").replace("postgres://", "postgresql://", 1),
    SESSION_COOKIE_SAMESITE="Lax",
    SESSION_COOKIE_SECURE=bool(os.getenv("RENDER")))
db = SQLAlchemy(app)
CSRFProtect(app)
from flask_wtf.csrf import CSRFError

@app.errorhandler(CSRFError)
def expired(error):
    flash("Page expired. Please try again.")
    return redirect("/register" if request.path == "/register" else "/")

class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(80), nullable=False)
    username = db.Column(db.String(40), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password = db.Column(db.String(256), nullable=False)

with app.app_context():
    db.create_all()

def current():
    return db.session.get(User, session.get("uid", 0))

@app.context_processor
def inject():
    return {"me": current()}

def private(f):
    @wraps(f)
    def inner(*a, **k):
        return f(*a, **k) if current() else redirect("/")
    return inner

@app.after_request
def no_cache(r):
    if request.endpoint != "static":
        r.headers["Cache-Control"] = "no-store"
    return r

@app.route("/", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        u = User.query.filter_by(email=request.form["email"].strip().lower()).first()
        if u and check_password_hash(u.password, request.form["password"]):
            session.clear()
            session["uid"] = u.id
            session.permanent = bool(request.form.get("remember"))
            return redirect("/dashboard")
        flash("Wrong email or password.")
    return page("index.html")

@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        name, email, pw = (request.form[k].strip() for k in ("name", "email", "password"))
        email = email.lower()
        if not name or "@" not in email or len(pw) < 8:
            flash("Enter your name, a valid email and 8+ password characters.")
        elif pw != request.form.get("confirm", "").strip():
            flash("Passwords do not match.")
        elif not request.form.get("username", "").strip():
            flash("Choose a username.")
        elif User.query.filter_by(username=request.form["username"].strip()).first():
            flash("That username is taken.")
        elif User.query.filter_by(email=email).first():
            flash("That email is already registered.")
        else:
            db.session.add(User(name=name, username=request.form["username"].strip(), email=email, password=generate_password_hash(pw)))
            db.session.commit()
            flash("Account created. Please log in.")
            return redirect("/")
    return page("register.html")

@app.post("/logout")
def logout():
    session.clear()
    return redirect("/logged-out")

@app.route("/logged-out")
def logged_out():
    return page("logged_out.html")

@app.route("/dashboard")
@private
def dashboard():
    return page("dashboard.html", user=current())

@app.route("/profile", methods=["GET", "POST"])
@private
def profile():
    u = current()
    if request.method == "POST":
        name = request.form["name"].strip()
        email = request.form["email"].strip().lower()
        other = User.query.filter_by(email=email).first()
        if not name or "@" not in email:
            flash("Enter a name and a valid email.")
        elif other and other.id != u.id:
            flash("That email is already used.")
        else:
            u.name, u.email = name, email
            db.session.commit()
            flash("Profile saved.")
            return redirect("/profile")
    return page("profile.html", user=u)

def signer():
    return URLSafeTimedSerializer(app.config["SECRET_KEY"], salt="reset")

@app.route("/forgot", methods=["GET", "POST"])
def forgot():
    link = None
    if request.method == "POST":
        u = User.query.filter_by(email=request.form["email"].strip().lower()).first()
        host = os.getenv("MAIL_SERVER")
        local = not os.getenv("RENDER") and request.remote_addr == "127.0.0.1"
        if u:
            path = "/reset/" + signer().dumps([u.id, u.password[-12:]])
            if host:
                m = EmailMessage()
                m["Subject"], m["From"], m["To"] = "Reset your password", os.getenv("MAIL_USERNAME"), u.email
                base = os.getenv("RENDER_EXTERNAL_URL", "http://127.0.0.1:5000")
                m.set_content(base + path)
                try:
                    with smtplib.SMTP(host, int(os.getenv("MAIL_PORT", "587")), timeout=20) as server:
                        server.starttls()
                        server.login(os.getenv("MAIL_USERNAME"), os.getenv("MAIL_PASSWORD"))
                        server.send_message(m)
                except (OSError, smtplib.SMTPException):
                    app.logger.exception("Mail failed")
            elif local:
                link = path
        if host:
            flash("If that email is registered, a reset link has been sent.")
        elif not link:
            flash("No reset link. Check the email, or set up mail in .env.")
    return page("forgot_password.html", link=link)

@app.route("/reset/<token>", methods=["GET", "POST"])
def reset(token):
    try:
        uid, mark = signer().loads(token, max_age=900)
    except BadData:
        uid, mark = 0, ""
    u = db.session.get(User, uid)
    if not u or u.password[-12:] != mark:
        flash("That reset link is invalid or expired.")
        return redirect("/forgot")
    if request.method == "POST":
        pw = request.form["password"].strip()
        if len(pw) < 8 or pw != request.form["confirm"].strip():
            flash("Use 8+ characters and make both passwords match.")
        else:
            u.password = generate_password_hash(pw)
            db.session.commit()
            flash("Password changed. Please log in.")
            return redirect("/")
    return page("reset_password.html")

TOOLS = {
    "flowchart": ("Flowchart generator", "Paste code or describe steps.", True),
    "code": ("Flowchart to code and error fixer", "Paste Mermaid to convert, or code to debug.", False),
    "voice-code": ("Voice or text to code", "Say or type what the program should do.", False),
    "voice-flowchart": ("Voice to flowchart", "Say or type the process.", True),
}

@app.route("/tool/<mode>")
@private
def tool(mode):
    if mode not in TOOLS:
        abort(404)
    name = {"flowchart": "flowchart", "code": "code_generator", "voice-code": "voice_to_code", "voice-flowchart": "voice_to_flowchart"}[mode]
    return page(name + ".html", mode=mode, tool=TOOLS[mode])

PROMPTS = {
    "flowchart": "Return only Mermaid 'flowchart TD' code for this code or description. Quote node labels.",
    "voice-flowchart": "Return only Mermaid 'flowchart TD' code for this process. Quote node labels.",
    "code": "Write {lang} code for the request or the flowchart image. Return only code; put any uncertainty in a code comment.",
    "fix": "List each error with line and reason, then give the corrected {lang} code.",
    "explain": "Explain this code in simple steps.",
    "voice-code": "Write {lang} code for this request. Return only code.",
    "chat": "You are a friendly programming tutor. Answer the question.",
}

@app.post("/api/<mode>")
def api(mode):
    if not current():
        return jsonify(error="Please log in again."), 401
    data = request.get_json(silent=True) or {}
    text = str(data.get("text", "")).strip()[:8000]
    key = os.getenv("GEMINI_API_KEY")
    image = data.get("image") if isinstance(data.get("image"), dict) else None
    if image and (image.get("mime") not in ("image/png", "image/jpeg", "image/webp") or len(str(image.get("data", ""))) > 5_600_000):
        return jsonify(error="Use a PNG, JPG or WEBP image under 4 MB."), 400
    if mode not in PROMPTS or not (text or image):
        return jsonify(error="Type something first."), 400
    if not key:
        return jsonify(error="Add GEMINI_API_KEY to .env and restart."), 503
    model = os.getenv("GEMINI_MODEL", "gemini-flash-latest")
    system = PROMPTS[mode].replace("{lang}", str(data.get("lang", "Python"))[:20])
    try:
        r = requests.post(
            f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent",
            headers={"x-goog-api-key": key}, timeout=60,
            json={"systemInstruction": {"parts": [{"text": system}]},
                  "contents": [{"parts": [{"text": text or "Convert this flowchart."}] + ([{"inlineData": {"mimeType": image["mime"], "data": image["data"]}}] if image else [])}]})
        r.raise_for_status()
        out = r.json()["candidates"][0]["content"]["parts"][0]["text"]
    except (requests.RequestException, KeyError, IndexError, ValueError):
        app.logger.exception("Gemini request failed")
        return jsonify(error="Gemini request failed. Check your key, limits and model name."), 502
    return jsonify(result=out)

if __name__ == "__main__":
    app.run()
