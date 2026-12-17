# ⚡ FitNova — Smart Health & Fitness Companion

Full-stack **Python (Flask + SQLite)** app: personalised plans, **gym tools with equipment selection**, an **animated exercise guide**, progress tracking and nutrition.
Rebuilt and completed from the old React "Health Logbook" project.

## ✨ Features
**Training**
- Onboarding → personalised weekly workout + diet plan (BMR/TDEE based, veg / non-veg / vegan Indian meals)
- 5 goals: Stay Fit, Fat Loss, Muscle Gain, Bulking, Endurance
- 🏋️ **Gym Tools** – pick the equipment you own (11 types); exercises unlock automatically
- 📖 **Exercise Guide** – 29 exercises, animated start/finish illustrations, steps, pro tips, common mistakes, filters by muscle / equipment / level
- 🛠️ **Routine Builder** – 2-6 day split (full body, upper/lower, push-pull-legs) built only from your equipment
- ⚖️ **1RM & Plate calculators**, ⏱️ **rest timer**

**Tracking**
- Weight trend with target line + ETA, activity log with auto calories burned (MET)
- Meals/macros, water tracker, daily streaks, 10 badges, mark-workout-complete
- BMI / BMR / TDEE / body-fat / ideal-weight / macro calculators

**Platform**
- Secure auth (hashed passwords, CSRF), dark mode, CSV export, account deletion, JSON API, `/healthz`
- Creative UI: generated gym-scene backgrounds, glassmorphism, crossfade exercise animations, scroll reveals
- GitHub Actions CI/CD + Render Blueprint + Docker

## ▶ Run locally
```bash
python -m venv .venv && source .venv/bin/activate     # Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt
python wsgi.py          # http://127.0.0.1:5000
pytest                  # 14 tests
```

## 🚀 Deploy
See **[DEPLOY.md](DEPLOY.md)** — GitHub push script, CI/CD pipeline, Render one-click Blueprint, Docker, env vars.

## 🗂 Structure
```
fitnova/  __init__.py main.py gym.py auth.py db.py security.py config.py
          services/ calculators.py plans.py insights.py gym_tools.py exercise_data.py
          templates/  static/{css,js,img/{exercises,equipment,bg,photos}}
scripts/generate_assets.py    # draws all exercise / equipment / background SVGs
tests/  .github/workflows/ci-cd.yml  render.yaml  Dockerfile  DEPLOY.md
```
> Health info is general guidance, not medical advice.
