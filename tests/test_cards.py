import pytest


async def _make_board_with_columns(auth_client) -> dict:
    return (await auth_client.post("/api/v1/boards", json={"title": "Work"})).json()


@pytest.mark.asyncio
async def test_create_card_appends_to_end(auth_client):
    board = await _make_board_with_columns(auth_client)
    col_id = board["columns"][0]["id"]

    first = await auth_client.post(
        "/api/v1/cards", json={"title": "A", "column_id": col_id}
    )
    second = await auth_client.post(
        "/api/v1/cards", json={"title": "B", "column_id": col_id}
    )
    assert first.status_code == 201 and second.status_code == 201
    assert second.json()["position"] > first.json()["position"]


@pytest.mark.asyncio
async def test_move_card_to_top_uses_fractional_position(auth_client):
    board = await _make_board_with_columns(auth_client)
    col_id = board["columns"][0]["id"]

    a = (await auth_client.post("/api/v1/cards", json={"title": "A", "column_id": col_id})).json()
    b = (await auth_client.post("/api/v1/cards", json={"title": "B", "column_id": col_id})).json()

    # Move card B above card A by targeting a position below A's position.
    resp = await auth_client.post(
        f"/api/v1/cards/{b['id']}/move",
        json={"column_id": col_id, "target_position": a["position"] - 1},
    )
    assert resp.status_code == 200
    # B should now sit before A — only one row was updated.
    assert resp.json()["position"] < a["position"]


@pytest.mark.asyncio
async def test_move_card_between_two_uses_midpoint(auth_client):
    board = await _make_board_with_columns(auth_client)
    col_id = board["columns"][0]["id"]

    a = (await auth_client.post("/api/v1/cards", json={"title": "A", "column_id": col_id})).json()
    b = (await auth_client.post("/api/v1/cards", json={"title": "B", "column_id": col_id})).json()
    c = (await auth_client.post("/api/v1/cards", json={"title": "C", "column_id": col_id})).json()

    # Drop C between A and B -> midpoint of their positions.
    target = (a["position"] + b["position"]) / 2
    resp = await auth_client.post(
        f"/api/v1/cards/{c['id']}/move",
        json={"column_id": col_id, "target_position": target},
    )
    pos = resp.json()["position"]
    assert a["position"] < pos < b["position"]


@pytest.mark.asyncio
async def test_move_card_to_another_column(auth_client):
    board = await _make_board_with_columns(auth_client)
    src, dst = board["columns"][0]["id"], board["columns"][1]["id"]

    card = (await auth_client.post("/api/v1/cards", json={"title": "X", "column_id": src})).json()
    resp = await auth_client.post(
        f"/api/v1/cards/{card['id']}/move", json={"column_id": dst}
    )
    assert resp.status_code == 200
    assert resp.json()["column_id"] == dst


@pytest.mark.asyncio
async def test_assign_user_triggers_background_email(auth_client, client, monkeypatch):
    sent: list[dict] = []

    async def fake_send(*, email, card_title, board_title):
        sent.append({"email": email, "card_title": card_title})

    # Patch the symbol used inside the card service.
    monkeypatch.setattr("app.services.card_service.send_assignee_email", fake_send)

    board = await _make_board_with_columns(auth_client)
    col_id = board["columns"][0]["id"]

    reg = await client.post(
        "/api/v1/auth/register",
        json={"email": "assignee@example.com", "password": "password123"},
    )
    assignee_id = reg.json()["id"]
    await auth_client.post(
        f"/api/v1/boards/{board['id']}/members",
        json={"user_id": assignee_id, "role": "editor"},
    )

    resp = await auth_client.post(
        "/api/v1/cards",
        json={"title": "Task", "column_id": col_id, "assignee_ids": [assignee_id]},
    )
    assert resp.status_code == 201
    assert sent == [{"email": "assignee@example.com", "card_title": "Task"}]


@pytest.mark.asyncio
async def test_add_comment(auth_client):
    board = await _make_board_with_columns(auth_client)
    col_id = board["columns"][0]["id"]
    card = (await auth_client.post("/api/v1/cards", json={"title": "C", "column_id": col_id})).json()

    resp = await auth_client.post(
        f"/api/v1/cards/{card['id']}/comments", json={"content": "Nice work"}
    )
    assert resp.status_code == 201
    assert resp.json()["content"] == "Nice work"
