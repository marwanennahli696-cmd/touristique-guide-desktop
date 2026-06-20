import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_FILE = os.path.join(BASE_DIR, "data", "cities.json")
ASSETS_DIR = os.path.join(BASE_DIR, "assets", "cities")
RESERVATIONS_FILE = os.path.join(BASE_DIR, "data", "reservations.json")

MYSQL = {
    "host": os.environ.get("MYSQL_HOST", "localhost"),
    "user": os.environ.get("MYSQL_USER", "root"),
    "password": os.environ.get("MYSQL_PASSWORD", ""),
    "database": os.environ.get("MYSQL_DB", "tourist_guide"),
}

FLASK_SECRET_KEY = os.environ.get("FLASK_SECRET_KEY", "dev-secret-key")
FLASK_DEBUG = True
FLASK_PORT = 5000

ADMIN_USER = os.environ.get("ADMIN_USER", "admin")
ADMIN_PASS = os.environ.get("ADMIN_PASS", "marwan2007")

SMTP_HOST = os.environ.get("SMTP_HOST", "smtp.gmail.com")
SMTP_PORT = int(os.environ.get("SMTP_PORT", "587"))
SMTP_USER = os.environ.get("SMTP_USER", "guidtoristique@gmail.com")
SMTP_PASS = os.environ.get("SMTP_PASS", "wnot pnjk oify gfea")
SMTP_FROM = os.environ.get("SMTP_FROM", "guidtoristique@gmail.com")
