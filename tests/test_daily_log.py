from datetime import timedelta

import pytest

def test_delete_nonexistant_log(client, make_user, login_as, make_daily_Log):
    uid = make_user()
    tid = make_daily_Log(uid)
    login_as(uid)
    r = client.post("/api/daily_logs/delete", json={"id": tid + 1})
    assert r.status_code == 404

def test_edit_nonexistant_description(client, make_user, login_as, make_daily_Log):
    uid = make_user()
    tid = make_daily_Log(uid)
    login_as(uid)
    r = client.post("/api/daily_logs/update/description", json={"id": tid + 1})
    assert r.status_code == 400

def test_edit_nonexistant_log(client, make_user, login_as, make_daily_Log):
    uid = make_user()
    tid = make_daily_Log(uid)
    login_as(uid)
    r = client.post("/api/daily_logs/update/description", json={"id": tid + 1, "description": "I dont exist"})
    assert r.status_code == 404
