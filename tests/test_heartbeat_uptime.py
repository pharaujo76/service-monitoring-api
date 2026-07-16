def test_heartbeat_unknown_service_returns_404(client, api_key_headers) -> None:
    response = client.post(
        "/services/999/heartbeat", json={"status": "healthy"}, headers=api_key_headers
    )
    assert response.status_code == 404


def test_heartbeat_and_uptime(client, api_key_headers) -> None:
    created = client.post(
        "/services", json={"name": "svc-uptime"}, headers=api_key_headers
    ).json()
    service_id = created["id"]

    client.post(
        f"/services/{service_id}/heartbeat",
        json={"status": "healthy", "latency_ms": 10},
        headers=api_key_headers,
    )
    client.post(
        f"/services/{service_id}/heartbeat",
        json={"status": "down"},
        headers=api_key_headers,
    )

    uptime = client.get(f"/services/{service_id}/uptime?minutes=60").json()
    assert uptime["total_checks"] == 2
    assert uptime["healthy_checks"] == 1
    assert uptime["uptime_percent"] == 50.0


def test_uptime_with_no_heartbeats_is_zero(client, api_key_headers) -> None:
    created = client.post(
        "/services", json={"name": "svc-empty"}, headers=api_key_headers
    ).json()

    uptime = client.get(f"/services/{created['id']}/uptime?minutes=60").json()
    assert uptime["total_checks"] == 0
    assert uptime["uptime_percent"] == 0.0


def test_uptime_invalid_window_returns_400(client) -> None:
    response = client.get("/services/1/uptime?minutes=0")
    assert response.status_code == 400
