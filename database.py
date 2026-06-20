import json
import os
from typing import Any, Dict, List, Optional

try:
    import pymysql
    import pymysql.cursors
    HAS_MYSQL = True
except ImportError:
    HAS_MYSQL = False

import config

if HAS_MYSQL:
    DB: Optional[pymysql.Connection] = None
else:
    DB = None


def _mysql_connect() -> Optional[Any]:
    if not HAS_MYSQL:
        return None
    try:
        return pymysql.connect(
            host=config.MYSQL["host"],
            user=config.MYSQL["user"],
            password=config.MYSQL["password"],
            database=config.MYSQL["database"],
            charset="utf8mb4",
            cursorclass=pymysql.cursors.DictCursor,
        )
    except Exception:
        return None


def _ensure_tables(c) -> None:
    if not HAS_MYSQL:
        return
    with c.cursor() as cur:
        cur.execute("""
            CREATE TABLE IF NOT EXISTS cities (
                id VARCHAR(50) PRIMARY KEY, name VARCHAR(100), subtitle VARCHAR(200),
                description TEXT, accent_r INT DEFAULT 80, accent_g INT DEFAULT 120,
                accent_b INT DEFAULT 160, image VARCHAR(300), map_url TEXT,
                population VARCHAR(50), language VARCHAR(50), currency VARCHAR(50),
                climate VARCHAR(50), lat FLOAT DEFAULT 0, lng FLOAT DEFAULT 0
            )
        """)
        for tbl in ("restaurants", "hotels", "transports", "places"):
            cur.execute(f"""
                CREATE TABLE IF NOT EXISTS {tbl} (
                    id INT AUTO_INCREMENT PRIMARY KEY, city_id VARCHAR(50),
                    name VARCHAR(200), image VARCHAR(300), note TEXT,
                    stars INT DEFAULT NULL,
                    FOREIGN KEY (city_id) REFERENCES cities(id) ON DELETE CASCADE
                )
            """)
        c.commit()


def get_db() -> Optional[Any]:
    global DB
    if DB is None and HAS_MYSQL:
        DB = _mysql_connect()
        if DB:
            _ensure_tables(DB)
    return DB


def close_db() -> None:
    global DB
    if DB:
        DB.close()
        DB = None


# ----- JSON helpers -----

def load_json() -> List[Dict[str, Any]]:
    if not os.path.exists(config.DATA_FILE):
        return []
    with open(config.DATA_FILE, "r", encoding="utf-8") as f:
        return json.load(f)


def save_json(data: List[Dict[str, Any]]) -> None:
    with open(config.DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def _city_to_row(c: Dict) -> Dict:
    s = c.get("stats") or {}
    loc = c.get("location") or {}
    a = c.get("accent") or [80, 120, 160]
    return {
        "id": c["id"], "name": c.get("name", ""), "subtitle": c.get("subtitle", ""),
        "description": c.get("description", ""), "image": c.get("image", ""),
        "map_url": c.get("map_url", ""), "population": s.get("population", ""),
        "language": s.get("language", ""), "currency": s.get("currency", ""),
        "climate": s.get("climate", ""), "lat": loc.get("lat", 0), "lng": loc.get("lng", 0),
        "accent_r": int(a[0]) if len(a) > 0 else 80,
        "accent_g": int(a[1]) if len(a) > 1 else 120,
        "accent_b": int(a[2]) if len(a) > 2 else 160,
    }


def _row_to_city(row: Dict) -> Dict:
    return {
        "id": row["id"], "name": row["name"], "subtitle": row.get("subtitle", ""),
        "description": row.get("description", ""), "image": row.get("image", ""),
        "map_url": row.get("map_url", ""),
        "accent": [row.get("accent_r", 80), row.get("accent_g", 120), row.get("accent_b", 160)],
        "stats": {"population": row.get("population", ""), "language": row.get("language", ""),
                   "currency": row.get("currency", ""), "climate": row.get("climate", "")},
        "location": {"lat": row.get("lat", 0), "lng": row.get("lng", 0)},
        "restaurants": [], "hotels": [], "transports": [], "places": [],
    }


# ----- Sync MySQL <-> JSON -----

def mysql_to_json() -> List[Dict[str, Any]]:
    db = get_db()
    if not db:
        return load_json()
    with db.cursor() as cur:
        cur.execute("SELECT * FROM cities")
        city_rows = cur.fetchall()
        cities = []
        for cr in city_rows:
            c = _row_to_city(cr)
            for tbl in ("restaurants", "hotels", "transports", "places"):
                cur.execute(f"SELECT * FROM {tbl} WHERE city_id=%s ORDER BY id", (cr["id"],))
                items = []
                for r in cur.fetchall():
                    item = {"name": r["name"]}
                    if r.get("image"):
                        item["image"] = r["image"]
                    if r.get("note"):
                        item["note"] = r["note"]
                    if r.get("stars") is not None:
                        item["stars"] = r["stars"]
                    items.append(item)
                c[tbl] = items
            cities.append(c)
    return cities


def json_to_mysql() -> bool:
    db = get_db()
    if not db:
        return False
    cities = load_json()
    with db.cursor() as cur:
        for c in cities:
            row = _city_to_row(c)
            cols = ", ".join(row.keys())
            vals = ", ".join(["%s"] * len(row))
            cur.execute(f"REPLACE INTO cities ({cols}) VALUES ({vals})", tuple(row.values()))
            cid = c["id"]
            for tbl in ("restaurants", "hotels", "transports", "places"):
                cur.execute(f"DELETE FROM {tbl} WHERE city_id=%s", (cid,))
                for item in c.get(tbl, []):
                    cur.execute(
                        f"INSERT INTO {tbl} (city_id, name, image, note, stars) VALUES (%s,%s,%s,%s,%s)",
                        (cid, item.get("name", ""), item.get("image", ""),
                         item.get("note", ""), item.get("stars"))
                    )
        db.commit()
    return True


# ----- CRUD on JSON (source of truth) -----

def get_all_cities() -> List[Dict[str, Any]]:
    return load_json()


def get_city(city_id: str) -> Optional[Dict[str, Any]]:
    for c in load_json():
        if c["id"] == city_id:
            return c
    return None


def save_city(data: Dict[str, Any]) -> Dict[str, Any]:
    cities = load_json()
    for i, c in enumerate(cities):
        if c["id"] == data["id"]:
            cities[i] = data
            break
    else:
        cities.append(data)
    save_json(cities)
    json_to_mysql()
    return data


def delete_city(city_id: str) -> bool:
    cities = load_json()
    new_cities = [c for c in cities if c["id"] != city_id]
    if len(new_cities) == len(cities):
        return False
    save_json(new_cities)
    json_to_mysql()
    return True


def add_item(city_id: str, section: str, item: Dict[str, Any]) -> Optional[Dict]:
    cities = load_json()
    for c in cities:
        if c["id"] == city_id:
            items = c.setdefault(section, [])
            items.append(item)
            save_json(cities)
            json_to_mysql()
            return item
    return None


def update_item(city_id: str, section: str, idx: int, item: Dict) -> Optional[Dict]:
    cities = load_json()
    for c in cities:
        if c["id"] == city_id:
            items = c.setdefault(section, [])
            if 0 <= idx < len(items):
                items[idx] = item
                save_json(cities)
                json_to_mysql()
                return item
    return None


def delete_item(city_id: str, section: str, idx: int) -> bool:
    cities = load_json()
    for c in cities:
        if c["id"] == city_id:
            items = c.setdefault(section, [])
            if 0 <= idx < len(items):
                items.pop(idx)
                save_json(cities)
                json_to_mysql()
                return True
    return False


# ----- Reservations -----

RESERVATIONS_FILE = os.path.join(os.path.dirname(config.DATA_FILE), "reservations.json")


def load_reservations():
    if not os.path.exists(RESERVATIONS_FILE):
        return []
    with open(RESERVATIONS_FILE, "r", encoding="utf-8") as f:
        return json.load(f)


def save_reservations(data):
    with open(RESERVATIONS_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def add_reservation(res):
    all_r = load_reservations()
    res["id"] = int(os.path.getmtime(RESERVATIONS_FILE) * 1000) if os.path.exists(RESERVATIONS_FILE) else 1
    res["status"] = "pending"
    all_r.append(res)
    save_reservations(all_r)
    return res


def get_reservations(status=None):
    all_r = load_reservations()
    if status:
        return [r for r in all_r if r["status"] == status]
    return all_r


def update_reservation_status(res_id, status):
    all_r = load_reservations()
    for r in all_r:
        if r.get("id") == res_id:
            r["status"] = status
            save_reservations(all_r)
            return r
    return None
