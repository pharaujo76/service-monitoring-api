def test_create_service_requires_api_key(client) -> None:
    response = client.post("/services", json={"name": "svc-a"})
    assert response.status_code == 401


def test_create_service_rejects_wrong_api_key(client) -> None:
    response = client.post(
        "/services", json={"name": "svc-a"}, headers={"X-API-Key": "wrong-key"}
    )
    assert response.status_code == 401


def test_create_and_list_services(client, api_key_headers) -> None:
    created = client.post(
        "/services",
        json={"name": "svc-a", "base_url": "https://a.local"},
        headers=api_key_headers,
    )
    assert created.status_code == 200
    assert created.json()["name"] == "svc-a"

    listed = client.get("/services")
    assert listed.status_code == 200
    assert any(s["name"] == "svc-a" for s in listed.json())


def test_get_service_by_id(client, api_key_headers) -> None:
    created = client.post(
        "/services", json={"name": "svc-b"}, headers=api_key_headers
    ).json()

    response = client.get(f"/services/{created['id']}")
    assert response.status_code == 200
    assert response.json()["name"] == "svc-b"


def test_get_service_not_found(client) -> None:
    response = client.get("/services/999")
    assert response.status_code == 404


def test_duplicate_service_name_conflicts(client, api_key_headers) -> None:
    client.post("/services", json={"name": "dup"}, headers=api_key_headers)
    response = client.post("/services", json={"name": "dup"}, headers=api_key_headers)
    assert response.status_code == 409
