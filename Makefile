run:     ; python wsgi.py
test:    ; pytest -q
assets:  ; python scripts/generate_assets.py
docker:  ; docker build -t fitnova . && docker run -p 8000:8000 -e SECRET_KEY=change-me fitnova
