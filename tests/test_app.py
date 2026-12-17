import re

import pytest

from fitnova import create_app
from fitnova.services import calculators as calc, plans


@pytest.fixture
def client(tmp_path):
    app = create_app({"TESTING": True, "DATABASE_PATH": str(tmp_path / "t.db"), "SECRET_KEY": "test"})
    return app.test_client()


def token(client, path="/login"):
    html = client.get(path).get_data(as_text=True)
    return re.search(r'name="_csrf" value="([^"]+)"', html).group(1)


def register(client, name="mayank", pw="Secret123"):
    t = token(client, "/register")
    return client.post("/register", data={"_csrf": t, "username": name, "email": f"{name}@ex.com",
                                          "password": pw, "confirm": pw}, follow_redirects=True)


def onboard(client):
    t = token(client, "/onboarding")
    return client.post("/onboarding", data={"_csrf": t, "age": 25, "gender": "male", "height_cm": 175, "weight_kg": 80,
                                            "target_weight": 72, "activity_level": "moderate", "experience": "beginner",
                                            "diet_pref": "veg", "goal": "fat-loss"}, follow_redirects=True)


def test_calculators():
    assert calc.bmi(80, 175) == 26.1
    assert calc.bmr(80, 175, 25, "male") == 1774
    assert calc.calorie_target(2500, "fat-loss") == 2000
    assert calc.calories_burned("Running", 30, 70) == 343


def test_plan_generation_all_goals():
    for goal in plans.GOALS:
        p = plans.generate_plan({"goal": goal, "weight_kg": 70, "height_cm": 170, "age": 30, "gender": "female",
                                 "activity_level": "light", "experience": "advanced", "diet_pref": "vegan"})
        assert len(p["workout"]["schedule"]) == 7 and len(p["diet"]["meals"]) == 4


def test_csrf_blocks_post(client):
    assert client.post("/login", data={"identifier": "a", "password": "b"}).status_code == 400


def test_full_flow(client):
    assert "Let's personalise" in register(client).get_data(as_text=True)
    assert "Hi mayank" in onboard(client).get_data(as_text=True)
    t = token(client, "/progress")
    r = client.post("/progress/weight", data={"_csrf": t, "weight_kg": 79.5}, follow_redirects=True)
    assert "Weight saved" in r.get_data(as_text=True)
    r = client.post("/progress/activity", data={"_csrf": t, "activity_type": "Running", "minutes": 30}, follow_redirects=True)
    assert "Logged 30 min" in r.get_data(as_text=True)
    client.post("/nutrition/meal", data={"_csrf": t, "name": "Dal rice", "calories": 600, "meal_type": "Lunch"})
    client.post("/nutrition/water", data={"_csrf": t, "ml": 250})
    for path in ["/dashboard", "/plan", "/progress", "/nutrition", "/goals", "/tools", "/achievements", "/profile"]:
        assert client.get(path).status_code == 200, path
    api = client.get("/api/dashboard").get_json()
    assert sum(api["minutes"]) == 30 and sum(api["water"]) == 250
    csv = client.get("/export.csv").get_data(as_text=True)
    assert "Dal rice" in csv and "Running" in csv
    r = client.post("/tools", data={"_csrf": t, "weight": 70, "height": 170, "age": 30, "gender": "male",
                                    "activity_level": "light"})
    assert "Calories &amp; macros by goal" in r.get_data(as_text=True)


def test_auth_guard_and_bad_login(client):
    assert client.get("/dashboard").status_code == 302
    register(client, "bob")
    client.post("/logout", data={"_csrf": token(client, "/onboarding")})
    r = client.post("/login", data={"_csrf": token(client), "identifier": "bob", "password": "wrong"})
    assert r.status_code == 401


def test_weak_password_rejected(client):
    t = token(client, "/register")
    r = client.post("/register", data={"_csrf": t, "username": "abc", "email": "a@b.co", "password": "short", "confirm": "short"})
    assert r.status_code == 400


def test_delete_account(client):
    register(client)
    t = token(client, "/onboarding")
    onboard(client)
    r = client.post("/profile/delete", data={"_csrf": t, "password": "Secret123"}, follow_redirects=True)
    assert "deleted" in r.get_data(as_text=True)


def test_404(client):
    assert client.get("/nope").status_code == 404


# ---------------- gym tools ----------------
import os

from fitnova.services import gym_tools as gt
from fitnova.services.exercise_data import EXERCISES


def test_every_exercise_has_images_on_disk():
    root = os.path.join(os.path.dirname(__file__), "..", "fitnova", "static")
    for ex in EXERCISES:
        assert ex["steps"] and ex["tips"] and ex["mistakes"]
        for img in ex["images"]:
            assert os.path.exists(os.path.join(root, img)), img


def test_equipment_filtering_and_guide_lookup():
    bw = gt.search([], only_mine=True)
    assert bw and all(e["equipment"] == ["bodyweight"] for e in bw)
    assert any(e["id"] == "bench-press" for e in gt.search(["barbell", "bench"], only_mine=True))
    assert not any(e["id"] == "bench-press" for e in gt.search(["barbell"], only_mine=True))
    assert gt.guide_id_for("Push-ups") == "push-up" and gt.guide_id_for("Back Squat") == "barbell-squat"


def test_routine_builder_respects_equipment():
    r = gt.build_routine(["dumbbells"], "muscle-gain", 4, "beginner")
    assert len(r["schedule"]) == 4
    from fitnova.services.exercise_data import BY_ID
    for d in r["schedule"]:
        for e in d["exercises"]:
            assert gt.can_do(BY_ID[e["id"]], ["dumbbells"])


def test_calculators_gym():
    assert gt.one_rep_max(100, 1)["orm"] == 100
    assert 110 < gt.one_rep_max(100, 5)["orm"] < 120
    b = gt.plate_breakdown(100)
    assert b["per_side"] == 40 and b["left_over"] == 0
    assert gt.plate_breakdown(10) is None


def test_gym_pages_and_equipment_flow(client):
    register(client)
    onboard(client)
    for path in ["/gym/", "/gym/exercises", "/gym/exercises?muscle=legs&mine=1", "/gym/exercise/squat",
                 "/gym/builder", "/gym/calculators"]:
        assert client.get(path).status_code == 200, path
    assert client.get("/gym/exercise/nope").status_code == 404
    t = token(client, "/gym/")
    r = client.post("/gym/equipment", data={"_csrf": t, "equipment": ["dumbbells", "bench", "hacker"]}, follow_redirects=True)
    assert "unlocked" in r.get_data(as_text=True)
    data = client.get("/gym/api/exercises").get_json()
    assert data["count"] > 0 and all("dumbbells" in e["equipment"] or e["equipment"] in (["bodyweight"], ["bench"], ["bench", "dumbbells"]) for e in data["exercises"])
    r = client.post("/gym/builder", data={"_csrf": t, "days": 3, "goal": "fat-loss", "experience": "beginner"})
    assert r.status_code == 200 and "Full Body A" in r.get_data(as_text=True)
    assert "Full Body A" in client.get("/gym/builder").get_data(as_text=True)  # saved
    r = client.post("/gym/calculators", data={"_csrf": t, "tool": "orm", "weight": 80, "reps": 6})
    assert "Estimated 1RM" in r.get_data(as_text=True)
    r = client.post("/gym/calculators", data={"_csrf": t, "tool": "plates", "target": 102.5, "bar": 20})
    assert "Per side" in r.get_data(as_text=True)


def test_plan_links_to_guide_and_healthz(client):
    assert client.get("/healthz").get_json()["status"] == "ok"
    register(client)
    onboard(client)
    assert "/gym/exercise/" in client.get("/plan").get_data(as_text=True)
