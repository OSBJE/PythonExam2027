def test_health_and_meta(client):
    assert client.get("/health").json == {"status": "ok"}
    meta = client.get("/meta").json
    assert meta["jump_types"] == ["FreeFly", "Belly", "Wingsuit", "Angle", "Other"]
    assert meta["ratings"] == ["Sad", "Neutral", "Happy"]


def test_register_and_login(client):
    created = client.post(
        "/auth/register", json={"username": "kari", "password": "pw", "email": "k@x.se"}
    )
    assert created.status_code == 201
    assert "password" not in str(created.json)
    login = client.post("/auth/login", json={"username": "kari", "password": "pw"})
    assert login.status_code == 200
    assert login.json["token"]


def test_duplicate_register_is_409(client):
    client.post("/auth/register", json={"username": "kari", "password": "pw"})
    assert client.post("/auth/register", json={"username": "kari"}).status_code == 409


def test_wrong_password_is_401(client):
    client.post("/auth/register", json={"username": "kari", "password": "pw"})
    response = client.post("/auth/login", json={"username": "kari", "password": "nope"})
    assert response.status_code == 401
    assert response.json["error"] == "unauthorized"


def test_jumps_need_a_token(client):
    assert client.get("/jumps").status_code == 401
    bad = client.get("/jumps", headers={"Authorization": "Bearer forged"})
    assert bad.status_code == 401


def test_jump_flow(client, auth_header):
    assert client.get("/jumps/next-number", headers=auth_header).json == {"next_number": 1}
    assert client.get("/jumps/latest", headers=auth_header).json == {"jump": None}

    weather = client.get(
        "/weather",
        query_string={"location": "Stockholm", "date": "2026-06-01"},
        headers=auth_header,
    ).json
    assert weather["place"]["name"] == "Stockholm"

    for number in (1, 3, 2):
        response = client.post(
            "/jumps",
            headers=auth_header,
            json={
                "jump_number": number,
                "jump_date": "2026-06-01",
                "location": "Stockholm",
                "altitude_ft": 13000,
                "equipment": "Sabre2",
                "jump_type": "FreeFly",
                "description": "Nice",
                "weather": weather if number == 3 else None,
            },
        )
        assert response.status_code == 201, response.json

    listing = client.get("/jumps", headers=auth_header).json["jumps"]
    assert [j["jump_number"] for j in listing] == [3, 2, 1]
    assert set(listing[0]) == {"id", "jump_number", "jump_date", "altitude_ft", "jump_type"}

    ascending = client.get("/jumps?sort=asc", headers=auth_header).json["jumps"]
    assert [j["jump_number"] for j in ascending] == [1, 2, 3]
    found = client.get("/jumps?search=2", headers=auth_header).json["jumps"]
    assert [j["jump_number"] for j in found] == [2]

    latest = client.get("/jumps/latest", headers=auth_header).json["jump"]
    assert latest["jump_number"] == 3
    assert latest["weather"]["summary"] == "Mainly clear"
    assert latest["latitude"] == 59.33

    rated = client.patch(
        f"/jumps/{latest['id']}/rating", json={"rating": "Happy"}, headers=auth_header
    )
    assert rated.json["rating"] == "Happy"

    share = client.get(f"/jumps/{latest['id']}/share", headers=auth_header).json["text"]
    assert "Jump #3" in share


def test_jump_errors(client, auth_header):
    body = {"jump_number": 1, "location": "X", "jump_type": "Belly"}
    assert client.post("/jumps", json=body, headers=auth_header).status_code == 201
    assert client.post("/jumps", json=body, headers=auth_header).status_code == 409
    bad_type = {**body, "jump_number": 2, "jump_type": "Tandem"}
    assert client.post("/jumps", json=bad_type, headers=auth_header).status_code == 400
    assert client.get("/jumps/999", headers=auth_header).status_code == 404
    assert client.get("/jumps?search=abc", headers=auth_header).status_code == 400
    unknown = client.get(
        "/weather", query_string={"location": "Atlantis", "date": "2026-06-01"}, headers=auth_header
    )
    assert unknown.status_code == 404


def test_profile_update(client, auth_header):
    assert client.get("/users/me", headers=auth_header).json["username"] == "ola"
    updated = client.put(
        "/users/me", json={"email": "new@x.se", "password": "pw2"}, headers=auth_header
    )
    assert updated.json["email"] == "new@x.se"
    relogin = client.post("/auth/login", json={"username": "ola", "password": "pw2"})
    assert relogin.status_code == 200
