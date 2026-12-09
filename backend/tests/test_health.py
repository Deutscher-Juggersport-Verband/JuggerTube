def test_health_returns_ok(client):
    response = client.get("/api/health")

    assert response.status_code == 200
    assert response.get_json() == {"status": "ok"}


def test_routes_outside_api_are_not_served_by_flask(client):
    assert client.get("/").status_code == 404
