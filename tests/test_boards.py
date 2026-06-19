import pytest


@pytest.mark.asyncio
async def test_create_board_seeds_default_columns(auth_client):
    resp = await auth_client.post("/api/v1/boards", json={"title": "Roadmap"})
    assert resp.status_code == 201
    body = resp.json()
    assert body["title"] == "Roadmap"
    titles = [c["title"] for c in body["columns"]]
    assert titles == ["To Do", "In Progress", "Done"]


@pytest.mark.asyncio
async def test_private_board_hidden_from_other_user(auth_client, client):
    board = (await auth_client.post("/api/v1/boards", json={"title": "Secret"})).json()

    # Register and authenticate a second, unrelated user.
    await client.post(
        "/api/v1/auth/register",
        json={"email": "intruder@example.com", "password": "password123"},
    )
    login = await client.post(
        "/api/v1/auth/login",
        data={"username": "intruder@example.com", "password": "password123"},
    )
    headers = {"Authorization": f"Bearer {login.json()['access_token']}"}

    resp = await client.get(f"/api/v1/boards/{board['id']}", headers=headers)
    assert resp.status_code == 403


@pytest.mark.asyncio
async def test_member_can_access_board(auth_client, client):
    board = (await auth_client.post("/api/v1/boards", json={"title": "Team"})).json()

    reg = await client.post(
        "/api/v1/auth/register",
        json={"email": "member@example.com", "password": "password123"},
    )
    member_id = reg.json()["id"]

    add = await auth_client.post(
        f"/api/v1/boards/{board['id']}/members",
        json={"user_id": member_id, "role": "editor"},
    )
    assert add.status_code == 201

    login = await client.post(
        "/api/v1/auth/login",
        data={"username": "member@example.com", "password": "password123"},
    )
    headers = {"Authorization": f"Bearer {login.json()['access_token']}"}
    resp = await client.get(f"/api/v1/boards/{board['id']}", headers=headers)
    assert resp.status_code == 200


@pytest.mark.asyncio
async def test_non_admin_cannot_add_members(auth_client, client):
    board = (await auth_client.post("/api/v1/boards", json={"title": "B"})).json()

    reg = await client.post(
        "/api/v1/auth/register",
        json={"email": "editor@example.com", "password": "password123"},
    )
    editor_id = reg.json()["id"]
    await auth_client.post(
        f"/api/v1/boards/{board['id']}/members",
        json={"user_id": editor_id, "role": "editor"},
    )
    login = await client.post(
        "/api/v1/auth/login",
        data={"username": "editor@example.com", "password": "password123"},
    )
    headers = {"Authorization": f"Bearer {login.json()['access_token']}"}

    # An editor (not admin) tries to add yet another member.
    reg2 = await client.post(
        "/api/v1/auth/register",
        json={"email": "third@example.com", "password": "password123"},
    )
    resp = await client.post(
        f"/api/v1/boards/{board['id']}/members",
        json={"user_id": reg2.json()["id"], "role": "viewer"},
        headers=headers,
    )
    assert resp.status_code == 403
