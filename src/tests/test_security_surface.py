from pathlib import Path


BACKEND_ROOT = Path(__file__).resolve().parents[2]


def test_api_documentation_routes_are_disabled_by_default(client):
    assert client.get("/docs").status_code == 404
    assert client.get("/redoc").status_code == 404
    assert client.get("/openapi.json").status_code == 404


def test_nginx_does_not_proxy_public_api_documentation():
    nginx_config = (BACKEND_ROOT / "deploy/nginx/kanri.conf").read_text()

    assert "location = /docs" in nginx_config
    assert "location = /openapi.json" in nginx_config
    assert "proxy_pass http://127.0.0.1:8000/docs" not in nginx_config
    assert "proxy_pass http://127.0.0.1:8000/openapi.json" not in nginx_config
