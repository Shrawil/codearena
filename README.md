# CodeArena
## Run locally (Windows PowerShell)
    python -m venv .venv
    .venv\Scripts\activate
    pip install -r requirements.txt
    copy .env.example .env      # then set a long random DJANGO_SECRET_KEY
    python manage.py migrate
    python manage.py createsuperuser
    python manage.py runserver
Tests: `python manage.py test`

Sample problems: `python manage.py seed_problems`
