from datetime import timedelta

import pytest


def test_2_sessions(client, make_user, login_as):
    uid1 = make_user("alice")
    make_user("bob")
    login_as(uid1)
    r = client.post("/api/login", json={"username": "bob", "password": "pw-for-tests"})
    assert r.status_code == 409

