from httpx import AsyncClient


async def test_auth_me_unauthenticated(client: AsyncClient) -> None:
    resp = await client.get("/auth/me")
    assert resp.status_code == 401


async def test_login_logout_flow(client: AsyncClient) -> None:
    resp = await client.post(
        "/auth/login",
        json={"email": "admin@example.com", "password": "correct-password"},
    )
    assert resp.status_code == 200
    assert resp.json() == {"authenticated": True, "email": "admin@example.com"}

    me_resp = await client.get("/auth/me")
    assert me_resp.status_code == 200
    assert me_resp.json()["email"] == "admin@example.com"

    logout_resp = await client.post("/auth/logout")
    assert logout_resp.status_code == 200
    assert logout_resp.json() == {"authenticated": False, "email": None}


async def test_login_rate_limit(client: AsyncClient) -> None:
    for _ in range(5):
        resp = await client.post(
            "/auth/login",
            json={"email": "admin@example.com", "password": "wrong-password"},
        )
        assert resp.status_code == 401

    locked_resp = await client.post(
        "/auth/login",
        json={"email": "admin@example.com", "password": "correct-password"},
    )
    assert locked_resp.status_code == 429
