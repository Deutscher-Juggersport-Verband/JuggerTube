def test_openapi_spec_and_swagger(client):
    spec = client.get("/api/docs/openapi.json").get_json()
    assert spec["info"]["title"] == "Juggertube API"
    assert spec["components"]["securitySchemes"]["ApiKey"] == {"type": "http", "scheme": "bearer"}

    imp = spec["paths"]["/api/import"]["post"]
    assert imp["tags"] == ["Import"]
    schema_ref = imp["requestBody"]["content"]["application/json"]["schema"]["$ref"]
    assert "ImportBody" in schema_ref
    params = {p["name"] for p in spec["paths"]["/api/videos"]["get"]["parameters"]}
    assert {"name", "team", "tournament", "category", "channel_id", "sort", "page"} <= params
    assert "/api/teams/{entity_id}" in spec["paths"]

    assert client.get("/api/docs/swagger/").status_code == 200
