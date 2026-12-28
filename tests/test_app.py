import os
os.environ["DATABASE_URL"] = "sqlite:///:memory:"
os.environ["GEMINI_API_KEY"] = ""
from app import app
app.config["WTF_CSRF_ENABLED"] = False

def test_flow():
    c = app.test_client()
    assert c.get("/dashboard").status_code == 302
    u = {"name": "Test", "username": "tester", "email": "t@x.com", "password": "password123", "confirm": "password123"}
    c.post("/register", data=u)
    assert c.post("/", data=u).location == "/dashboard"
    for p in ["/dashboard", "/profile", "/tool/flowchart", "/tool/code", "/tool/voice-code", "/tool/voice-flowchart"]:
        assert c.get(p).status_code == 200
    assert c.post("/api/chat", json={"text": "hi"}).status_code == 503
    c.post("/logout")
    assert c.get("/dashboard").status_code == 302
    assert c.get("/forgot").status_code == 200
    r = c.post("/forgot", data={"email": "t@x.com"})
    link = r.text.split('href="/reset/')[1].split('"')[0]
    assert c.post("/reset/" + link, data={"password": "newpass123", "confirm": "newpass123"}).location == "/"
    assert c.get("/reset/" + link).location == "/forgot"
    assert c.post("/", data={"email": "t@x.com", "password": "newpass123"}).location == "/dashboard"
    c.post("/profile", data={"name": "New Name", "email": "t@x.com"})
    assert "New Name" in c.get("/dashboard").text
    assert "logged out" in c.post("/logout", follow_redirects=True).text
