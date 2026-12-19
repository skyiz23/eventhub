# EventHub Backend

Conference management API built with Django 5 and Django REST Framework.

## Setup

```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

Run the tests with `python manage.py test`.

## Endpoints

| Method | URL | Purpose |
|---|---|---|
| POST | `/api/auth/register/` | Create an account |
| POST | `/api/auth/login/` | Log in with email, get a token |
| GET, POST | `/api/categories/` | List or create categories |
| GET, POST | `/api/events/` | List or create events |
| GET, PUT, PATCH, DELETE | `/api/events/<id>/` | Read, update or delete an event |
| POST | `/api/events/<id>/attend/` | Register for an event |

Event filters: `?category=web-dev`, `?min_price=10`, `?max_price=50`, `?search=django`.

Send the token as `Authorization: Token <token>`.
