def test_open_incidents_lists_down_services(client, api_key_headers) -> None:
    created = client.post(
        "/services", json={"name": "svc-incident"}, headers=api_key_headers
    ).json()
    service_id = created["id"]
    client.post(
        f"/services/{service_id}/heartbeat",
        json={"status": "down"},
        headers=api_key_headers,
    )

    incidents = client.get("/incidents/open").json()
    assert any(
        i["service_id"] == service_id and i["last_status"] == "down" for i in incidents
    )


def test_open_incidents_excludes_healthy_services(client, api_key_headers) -> None:
    created = client.post(
        "/services", json={"name": "svc-healthy"}, headers=api_key_headers
    ).json()
    service_id = created["id"]
    client.post(
        f"/services/{service_id}/heartbeat",
        json={"status": "healthy"},
        headers=api_key_headers,
    )

    incidents = client.get("/incidents/open").json()
    assert not any(i["service_id"] == service_id for i in incidents)
