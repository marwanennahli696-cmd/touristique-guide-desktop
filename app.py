import os
import sys
import json
import smtplib
import urllib.parse
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from datetime import datetime

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from flask import Flask, render_template, jsonify, send_file, abort, request, session, redirect
from markupsafe import Markup

import database
import config
import translations

app = Flask(__name__, static_folder="static", static_url_path="/static")
app.secret_key = config.FLASK_SECRET_KEY
app.config["SESSION_PERMANENT"] = False


def get_lang():
    return session.get("lang", "fr")


def translate(key, **kwargs):
    lang = get_lang()
    t = translations.TRANSLATIONS.get(lang, translations.TRANSLATIONS["fr"])
    val = t.get(key)
    if val is None:
        val = translations.TRANSLATIONS["fr"].get(key, key)
    if kwargs:
        val = val.format(**kwargs)
    return Markup(val) if "&" in str(val) else val


def translate_city(city, lang):
    if not city:
        return city
    cid = city.get("id", "")
    ct = translations.CITY_TRANSLATIONS.get(cid, {})
    lang_data = ct.get(lang, {}) if lang != "fr" else {}
    city = dict(city)
    city["name"] = lang_data.get("name", city.get("name", ""))
    city["subtitle"] = lang_data.get("subtitle", city.get("subtitle", ""))
    city["description"] = lang_data.get("description", city.get("description", ""))
    it = translations.ITEM_TRANSLATIONS.get(lang, {})
    for section in ("restaurants", "hotels", "transports", "places"):
        items = city.get(section, [])
        if not items:
            continue
        new_items = []
        for item in items:
            item = dict(item)
            note = item.get("note", "")
            if note in it:
                item["note"] = it[note]
            elif lang == "ar" and note in translations.ITEM_TRANSLATIONS.get("ar", {}):
                item["note"] = translations.ITEM_TRANSLATIONS["ar"][note]
            new_items.append(item)
        city[section] = new_items
    return city


@app.template_filter("img")
def img_url(path):
    if not path:
        return ""
    path = path.replace("\\", "/")
    if path.startswith("/"):
        return path
    return "/" + path


@app.context_processor
def inject_translations():
    lang = get_lang()
    return dict(_=translate, lang=lang, dir_="rtl" if lang == "ar" else "ltr")


@app.teardown_appcontext
def _close_db(_exc):
    database.close_db()


@app.route("/")
def index():
    if "user" not in session:
        return render_template("signup.html")
    lang = get_lang()
    cities = database.get_all_cities()
    cities = [translate_city(c, lang) for c in cities]
    return render_template("index.html", cities=cities, user=session["user"])

@app.route("/signup")
def signup():
    if "user" in session:
        return redirect("/")
    return render_template("signup.html")

@app.route("/signin", methods=["POST"])
def signin():
    session["user"] = {
        "first_name": request.form["first_name"],
        "last_name": request.form["last_name"],
        "email": request.form["email"],
        "country": request.form["country"],
        "phone": request.form.get("phone", ""),
        "birthdate": request.form.get("birthdate", ""),
    }
    return redirect("/")

@app.route("/signout")
def signout():
    session.pop("user", None)
    return redirect("/signup")


@app.route("/set_lang/<lang>")
def set_lang(lang):
    if lang in ("fr", "en", "ar"):
        session["lang"] = lang
    return redirect(request.referrer or "/")


@app.route("/city/<city_id>")
def city_detail(city_id):
    if "user" not in session:
        return render_template("signup.html")
    lang = get_lang()
    city = database.get_city(city_id)
    if not city:
        cities = database.get_all_cities()
        cities = [translate_city(c, lang) for c in cities]
        return render_template("index.html", cities=cities, error=translate("ville_introuvable"), user=session.get("user"))
    city = translate_city(city, lang)
    return render_template("city.html", city=city, user=session.get("user"))


@app.route("/api/cities")
def api_cities():
    if "user" not in session:
        return jsonify({"error": "not logged in"}), 401
    return jsonify(database.get_all_cities())


@app.route("/api/city/<city_id>")
def api_city(city_id):
    c = database.get_city(city_id)
    if not c:
        return jsonify({"error": "not found"}), 404
    return jsonify(c)


@app.route("/api/chat", methods=["POST"])
def api_chat():
    msg = request.json.get("message", "").lower()
    lang = request.json.get("lang", "fr")
    cities = database.get_all_cities()

    rest_kw = ["restaurant", "manger", "eat", "مطعم", "أكل"]
    hotel_kw = ["hôtel", "hotel", "dormir", "sleep", "فندق", "نوم"]
    trans_kw = ["transport", "bus", "train", "مواصلات", "حافلة", "قطار"]
    place_kw = ["visit", "voir", "lieu", "place", "visiter", "see", "زيارة", "مكان", "رؤية"]

    for c in cities:
        cname = c["name"].lower()
        cname_ar = translations.CITY_TRANSLATIONS.get(c["id"], {}).get("ar", {}).get("name", "").lower()
        if cname in msg or (cname_ar and cname_ar in msg):
            name = translate_city(dict(c), lang)["name"]
            parts = []
            if any(k in msg for k in rest_kw):
                parts.append(("chat_restaurants", c.get("restaurants", [])))
            if any(k in msg for k in hotel_kw):
                parts.append(("chat_hotels", c.get("hotels", [])))
            if any(k in msg for k in trans_kw):
                parts.append(("chat_transports", c.get("transports", [])))
            if any(k in msg for k in place_kw):
                parts.append(("chat_lieux", c.get("places", [])))
            if not parts:
                desc = translate_city(dict(c), lang).get("description", "")
                return jsonify({"reply": f"{name} — {desc}"})
            replies = []
            for label_key, items in parts:
                label = translate(label_key, name=name)
                names = [i["name"] for i in items]
                if names:
                    replies.append(label + ", ".join(names))
            if not replies:
                replies.append(translate_city(dict(c), lang).get("description", ""))
            return jsonify({"reply": "\n\n".join(replies)})
    return jsonify({"reply": translate("chat_fallback")})

def send_email(to_email, subject, body):
    if not config.SMTP_USER or not config.SMTP_PASS:
        return False, "SMTP_USER ou SMTP_PASS vide"
    try:
        m = MIMEMultipart("alternative")
        m["From"] = config.SMTP_FROM
        m["To"] = to_email
        m["Subject"] = subject
        m.attach(MIMEText(body, "plain", "utf-8"))
        server = smtplib.SMTP(config.SMTP_HOST, config.SMTP_PORT, timeout=15)
        server.starttls()
        server.login(config.SMTP_USER, config.SMTP_PASS)
        server.sendmail(config.SMTP_FROM, [to_email], m.as_bytes())
        server.quit()
        return True, "OK"
    except Exception as e:
        return False, str(e)


@app.route("/api/admin/login", methods=["POST"])
def api_admin_login():
    data = request.json
    if data and data.get("username") == config.ADMIN_USER and data.get("password") == config.ADMIN_PASS:
        session["admin"] = True
        return jsonify({"ok": True})
    return jsonify({"ok": False}), 401

@app.route("/admin", methods=["GET", "POST"])
def admin_login():
    if request.method == "POST":
        if request.form.get("username") == config.ADMIN_USER and request.form.get("password") == config.ADMIN_PASS:
            session["admin"] = True
            return redirect("/admin/dashboard")
        return render_template("admin_login.html", error=translate("admin_login_error"))
    if session.get("admin"):
        return redirect("/admin/dashboard")
    return render_template("admin_login.html")


@app.route("/admin/dashboard")
def admin_dashboard():
    if not session.get("admin"):
        return redirect("/admin")
    reservations = database.get_reservations()
    for r in reservations:
        raw = r.get("menu_items", "")
        if raw:
            try:
                items = json.loads(raw)
                r["menu_display"] = ", ".join(["{} x{}".format(m.get("key",""), m.get("qty","")) for m in items])
            except:
                r["menu_display"] = raw
        else:
            r["menu_display"] = ""
    reservations.reverse()
    msg = request.args.get("msg", "")
    return render_template("admin_dashboard.html", reservations=reservations, msg=msg)


@app.route("/admin/accept/<int:res_id>")
def admin_accept(res_id):
    if not session.get("admin"):
        return redirect("/admin")
    r = database.update_reservation_status(res_id, "accepted")
    if r:
        menu = r.get("menu_items","")
        if menu:
            try: menu = json.loads(menu); menu = "\n".join(["- {} x {}".format(m.get("key",""), m.get("qty","")) for m in menu])
            except: pass
        body = translate("email_body_accepted", name=r.get("name",""), item=r.get("item_name",""),
                         category=r.get("category",""), city=r.get("city_name",""),
                         checkin=r.get("date_res",""), checkout=r.get("nights",""),
                         guests=str(r.get("persons","")), menu_items=menu)
        subject = translate("email_subject_accepted")
        ok, err = send_email(r.get("email",""), subject, body)
        if ok:
            return redirect("/admin/dashboard?msg=" + urllib.parse.quote("Email envoyé à " + r.get("email","")))
        else:
            return redirect("/admin/dashboard?msg=" + urllib.parse.quote("Email ÉCHEC: " + err))
    return redirect("/admin/dashboard?msg=" + urllib.parse.quote("Réservation acceptée"))


@app.route("/admin/refuse/<int:res_id>")
def admin_refuse(res_id):
    if not session.get("admin"):
        return redirect("/admin")
    r = database.update_reservation_status(res_id, "refused")
    if r:
        body = translate("email_body_refused", name=r.get("name",""), item=r.get("item_name",""),
                         category=r.get("category",""), city=r.get("city_name",""),
                         checkin=r.get("date_res",""), guests=str(r.get("persons","")))
        subject = translate("email_subject_refused")
        ok, err = send_email(r.get("email",""), subject, body)
        if ok:
            return redirect("/admin/dashboard?msg=" + urllib.parse.quote("Email envoyé à " + r.get("email","")))
        else:
            return redirect("/admin/dashboard?msg=" + urllib.parse.quote("Email ÉCHEC: " + err))
    return redirect("/admin/dashboard?msg=" + urllib.parse.quote("Réservation refusée"))


@app.route("/admin/generate")
def admin_generate():
    if not session.get("admin"):
        return redirect("/admin")
    return redirect("/admin/dashboard?msg=" + translate("admin_generate_ok"))


@app.route("/admin/logout")
def admin_logout():
    session.pop("admin", None)
    return redirect("/admin")


@app.route("/admin/cities")
def admin_cities():
    if not session.get("admin"):
        return redirect("/admin")
    cities = database.get_all_cities()
    msg = request.args.get("msg", "")
    return render_template("admin_cities.html", cities=cities, msg=msg)


@app.route("/admin/cities/save", methods=["POST"])
def admin_city_save():
    if not session.get("admin"):
        return redirect("/admin")
    data = {
        "id": request.form["id"],
        "name": request.form["name"],
        "subtitle": request.form.get("subtitle", ""),
        "description": request.form.get("description", ""),
        "image": request.form.get("image", ""),
        "map_url": request.form.get("map_url", ""),
        "accent": [82, 116, 158],
        "stats": {
            "population": request.form.get("population", ""),
            "language": request.form.get("language", ""),
            "currency": request.form.get("currency", "MAD"),
            "climate": request.form.get("climate", ""),
        },
        "location": {
            "lat": float(request.form.get("lat", 0) or 0),
            "lng": float(request.form.get("lng", 0) or 0),
        },
        "restaurants": [],
        "hotels": [],
        "transports": [],
        "places": [],
    }
    orig = request.form.get("original_id", "")
    if orig and orig != data["id"]:
        database.delete_city(orig)
    existing = database.get_city(data["id"])
    if existing:
        data["restaurants"] = existing.get("restaurants", [])
        data["hotels"] = existing.get("hotels", [])
        data["transports"] = existing.get("transports", [])
        data["places"] = existing.get("places", [])
    database.save_city(data)
    return redirect("/admin/cities?msg=Ville enregistr%C3%A9e")


@app.route("/admin/cities/delete/<city_id>", methods=["POST"])
def admin_city_delete(city_id):
    if not session.get("admin"):
        return redirect("/admin")
    database.delete_city(city_id)
    return redirect("/admin/cities?msg=Ville supprim%C3%A9e")


@app.route("/admin/cities/<city_id>/add_item/<section>", methods=["POST"])
def admin_add_item(city_id, section):
    if not session.get("admin"):
        return redirect("/admin")
    item = {
        "name": request.form["name"],
        "image": request.form.get("image", ""),
        "note": request.form.get("note", ""),
    }
    stars = request.form.get("stars", "")
    if stars:
        item["stars"] = int(stars)
    database.add_item(city_id, section, item)
    return redirect("/admin/cities?msg=%C3%89l%C3%A9ment+ajout%C3%A9")


@app.route("/admin/cities/<city_id>/update_item/<section>/<int:idx>", methods=["POST"])
def admin_update_item(city_id, section, idx):
    if not session.get("admin"):
        return redirect("/admin")
    item = {
        "name": request.form["name"],
        "image": request.form.get("image", ""),
        "note": request.form.get("note", ""),
    }
    stars = request.form.get("stars", "")
    if stars:
        item["stars"] = int(stars)
    database.update_item(city_id, section, idx, item)
    return redirect("/admin/cities?msg=%C3%89l%C3%A9ment+modifi%C3%A9")


@app.route("/admin/cities/<city_id>/delete_item/<section>/<int:idx>", methods=["POST"])
def admin_delete_item(city_id, section, idx):
    if not session.get("admin"):
        return redirect("/admin")
    database.delete_item(city_id, section, idx)
    return redirect("/admin/cities?msg=%C3%89l%C3%A9ment+supprim%C3%A9")


@app.route("/api/reserve", methods=["POST"])
def api_reserve():
    if "user" not in session:
        return jsonify({"error": "not logged in"}), 401
    data = request.json
    if not data:
        return jsonify({"error": "no data"}), 400
    res = {
        "user_email": session["user"].get("email", ""),
        "name": data.get("name", ""),
        "email": data.get("email", ""),
        "phone": data.get("phone", ""),
        "birthdate": data.get("birthdate", ""),
        "city_id": data.get("city_id", ""),
        "city_name": data.get("city_name", ""),
        "category": data.get("category", ""),
        "item_name": data.get("item_name", ""),
        "date_res": data.get("date_res", ""),
        "nights": data.get("nights", ""),
        "persons": data.get("persons", ""),
        "total": data.get("total", ""),
        "menu_items": data.get("menu_items", ""),
        "created_at": datetime.now().isoformat(),
    }
    saved = database.add_reservation(res)
    return jsonify({"ok": True, "id": saved.get("id")})


@app.route("/assets/cities/<path:filename>")
def assets(filename):
    safe_path = os.path.normpath(os.path.join(config.ASSETS_DIR, filename))
    if not safe_path.startswith(os.path.normpath(config.ASSETS_DIR)):
        abort(403)
    if not os.path.exists(safe_path):
        abort(404)
    return send_file(safe_path)


if __name__ == "__main__":
    app.run(debug=config.FLASK_DEBUG, port=config.FLASK_PORT, host="0.0.0.0")
