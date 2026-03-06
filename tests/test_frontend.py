from fastapi.testclient import TestClient

from app.main import create_app


def test_root_serves_html():
    app = create_app()
    client = TestClient(app)

    resp = client.get("/")
    assert resp.status_code == 200
    assert "text/html" in resp.headers.get("content-type", "")
    assert "SMS Register" in resp.text


def test_static_assets_accessible():
    app = create_app()
    client = TestClient(app)

    js = client.get("/static/app.js")
    assert js.status_code == 200
    assert "javascript" in js.headers.get("content-type", "")

    css = client.get("/static/styles.css")
    assert css.status_code == 200
    assert "text/css" in css.headers.get("content-type", "")

