import os
import re
import secrets
import threading
import webbrowser
from datetime import date, datetime, timedelta
import mysql.connector
from flask import Flask, jsonify, render_template, request

app = Flask(__name__)

DB = {
    "host": os.getenv("DB_HOST", "localhost"),
    "user": os.getenv("DB_USER", "root"),
    "password": os.getenv("DB_PASSWORD", ""),
    "database": os.getenv("DB_NAME", "mangaluru_tourism"),
}

SORTS = {
    "rating": "b.rating DESC, b.name",
    "price": "b.price_level ASC, b.name",
    "name": "b.name ASC",
}

SELECT = """
SELECT b.id, b.name, c.name AS cat, b.area, b.price_level AS price,
       b.rating, b.description AS `desc`, b.phone,
       (b.created_at > NOW() - INTERVAL 7 DAY) AS isNew
FROM businesses b JOIN categories c ON c.id = b.category_id
"""


def run(sql, params=(), write=False):
    conn = mysql.connector.connect(**DB)
    try:
        cur = conn.cursor(dictionary=True)
        cur.execute(sql, params)
        if write:
            conn.commit()
            return cur.lastrowid
        return cur.fetchall()
    finally:
        conn.close()


def clean(row):
    row["rating"] = float(row["rating"])
    row["isNew"] = bool(row["isNew"])
    return row


@app.route("/")
def home():
    return render_template("index.html")


@app.route("/api/categories")
def categories():
    return jsonify(run("SELECT id, name FROM categories ORDER BY id"))


@app.route("/api/businesses", methods=["GET"])
def list_businesses():
    where, params = [], []

    q = request.args.get("q", "").strip()
    if q:
        where.append("(b.name LIKE %s OR b.area LIKE %s OR b.description LIKE %s OR c.name LIKE %s)")
        params += [f"%{q}%"] * 4

    cat = request.args.get("category", "").strip()
    if cat and cat != "All":
        where.append("c.name = %s")
        params.append(cat)

    budget = request.args.get("budget", "0")
    if budget in ("1", "2", "3"):
        where.append("b.price_level = %s")
        params.append(int(budget))

    ids = request.args.get("ids", "")
    if ids:
        id_list = [int(i) for i in ids.split(",") if i.isdigit()][:100]
        if not id_list:
            return jsonify([])
        where.append("b.id IN (" + ",".join(["%s"] * len(id_list)) + ")")
        params += id_list

    sql = SELECT
    if where:
        sql += " WHERE " + " AND ".join(where)
    sql += " ORDER BY " + SORTS.get(request.args.get("sort", "rating"), SORTS["rating"])

    return jsonify([clean(r) for r in run(sql, params)])


@app.route("/api/businesses", methods=["POST"])
def add_business():
    d = request.get_json(silent=True) or {}
    name = str(d.get("name", "")).strip()
    area = str(d.get("area", "")).strip()
    desc = str(d.get("desc", "")).strip()
    phone = str(d.get("phone", "")).strip()
    cat = str(d.get("cat", "")).strip()

    try:
        price = int(d.get("price", 0))
    except (TypeError, ValueError):
        price = 0

    if not (name and area and desc and cat):
        return jsonify(error="Fill in the name, category, area and description."), 400
    if len(name) > 60 or len(area) > 40 or len(desc) > 160:
        return jsonify(error="One of the fields is too long."), 400
    if not re.fullmatch(r"[0-9+ ]{10,15}", phone):
        return jsonify(error="Enter a phone number with 10 to 15 digits."), 400
    if price not in (1, 2, 3):
        return jsonify(error="Choose a price level."), 400

    found = run("SELECT id FROM categories WHERE name = %s", (cat,))
    if not found:
        return jsonify(error="Choose a valid category."), 400

    new_id = run(
        "INSERT INTO businesses (name, category_id, area, price_level, description, phone) "
        "VALUES (%s, %s, %s, %s, %s, %s)",
        (name, found[0]["id"], area, price, desc, phone),
        write=True,
    )
    row = run(SELECT + " WHERE b.id = %s", (new_id,))[0]
    return jsonify(clean(row)), 201


# Capacity is counted per day, or per time slot for Food places (visit_time is NULL otherwise).
SUM_SQL = ("SELECT COALESCE(SUM(guests), 0) AS n FROM bookings "
           "WHERE business_id = %s AND visit_date = %s AND visit_time <=> %s AND status = 'Confirmed'")

BOOKING_SELECT = """
SELECT k.reference, b.name AS business, k.guest_name AS name, k.guest_phone AS phone,
       k.visit_date, k.visit_time, k.guests, k.notes, k.status
FROM bookings k JOIN businesses b ON b.id = k.business_id
"""


def digits(s):
    return str(s).replace(" ", "")


def parse_slot(t):
    when = datetime.strptime(str(t), "%H:%M")
    if not (11 <= when.hour <= 21) or when.minute not in (0, 30):
        raise ValueError("slot")
    return when.strftime("%H:%M:00")


def show_time(t):
    if t is None:
        return None
    secs = int(t.total_seconds())
    return f"{secs // 3600:02d}:{secs % 3600 // 60:02d}"


@app.route("/api/availability")
def availability():
    try:
        bid = int(request.args.get("business_id", ""))
        day = date.fromisoformat(request.args.get("date", ""))
        raw = request.args.get("time")
        slot = parse_slot(raw) if raw else None
    except ValueError:
        return jsonify(error="Choose a valid date and time."), 400
    biz = run("SELECT daily_capacity FROM businesses WHERE id = %s", (bid,))
    if not biz:
        return jsonify(error="Business not found."), 404
    booked = int(run(SUM_SQL, (bid, day, slot))[0]["n"])
    return jsonify(left=max(biz[0]["daily_capacity"] - booked, 0))


@app.route("/api/bookings", methods=["POST"])
def create_booking():
    d = request.get_json(silent=True) or {}
    name = str(d.get("guest_name", "")).strip()
    phone = str(d.get("guest_phone", "")).strip()
    notes = str(d.get("notes", "")).strip()
    try:
        bid = int(d.get("business_id"))
        guests = int(d.get("guests"))
        day = date.fromisoformat(str(d.get("visit_date", "")))
    except (TypeError, ValueError):
        return jsonify(error="Fill in every field with valid values."), 400

    today = date.today()
    if not name or len(name) > 60:
        return jsonify(error="Enter your name (up to 60 characters)."), 400
    if not re.fullmatch(r"[0-9+ ]{10,15}", phone):
        return jsonify(error="Enter a phone number with 10 to 15 digits."), 400
    if not 1 <= guests <= 10:
        return jsonify(error="Guests must be between 1 and 10."), 400
    if len(notes) > 160:
        return jsonify(error="Notes can be up to 160 characters."), 400
    if day < today or day > today + timedelta(days=180):
        return jsonify(error="Pick a date from today up to 180 days ahead."), 400

    cat_row = run("SELECT c.name AS cat FROM businesses b JOIN categories c ON c.id = b.category_id WHERE b.id = %s", (bid,))
    if not cat_row:
        return jsonify(error="Business not found."), 404

    slot = None
    if cat_row[0]["cat"] == "Food":
        try:
            slot = parse_slot(d.get("visit_time"))
        except ValueError:
            return jsonify(error="Choose a time between 11:00 and 21:30."), 400
        if day == today and slot <= datetime.now().strftime("%H:%M:%S"):
            return jsonify(error="That time has already passed today. Pick a later time or another date."), 400

    conn = mysql.connector.connect(**DB)
    try:
        cur = conn.cursor(dictionary=True)
        conn.start_transaction()
        # Lock the business row so two people cannot take the last place at once.
        cur.execute("SELECT id, name, daily_capacity FROM businesses WHERE id = %s FOR UPDATE", (bid,))
        biz = cur.fetchone()
        if not biz:
            conn.rollback()
            return jsonify(error="Business not found."), 404
        cur.execute(SUM_SQL, (bid, day, slot))
        left = biz["daily_capacity"] - int(cur.fetchone()["n"])
        if guests > left:
            conn.rollback()
            return jsonify(error=f"Only {max(left, 0)} place(s) left for that date and time. Pick another or fewer guests."), 409
        ref = "MNG-" + secrets.token_hex(3).upper()
        cur.execute(
            "INSERT INTO bookings (reference, business_id, guest_name, guest_phone, visit_date, visit_time, guests, notes) "
            "VALUES (%s, %s, %s, %s, %s, %s, %s, %s)",
            (ref, bid, name, phone, day, slot, guests, notes or None),
        )
        conn.commit()
    finally:
        conn.close()

    return jsonify(reference=ref, business=biz["name"], name=name, phone=phone,
                   visit_date=day.isoformat(), visit_time=slot[:5] if slot else None,
                   guests=guests, notes=notes, status="Confirmed"), 201


@app.route("/api/bookings/lookup")
def lookup_booking():
    ref = request.args.get("ref", "").strip().upper()
    phone = digits(request.args.get("phone", ""))
    rows = run(BOOKING_SELECT + " WHERE k.reference = %s AND REPLACE(k.guest_phone, ' ', '') = %s", (ref, phone))
    if not rows:
        return jsonify(error="No booking matches that reference and phone number."), 404
    rows[0]["visit_date"] = rows[0]["visit_date"].isoformat()
    rows[0]["visit_time"] = show_time(rows[0]["visit_time"])
    return jsonify(rows[0])


@app.route("/api/bookings/cancel", methods=["POST"])
def cancel_booking():
    d = request.get_json(silent=True) or {}
    ref = str(d.get("ref", "")).strip().upper()
    phone = digits(d.get("phone", ""))
    conn = mysql.connector.connect(**DB)
    try:
        cur = conn.cursor()
        cur.execute(
            "UPDATE bookings SET status = 'Cancelled' "
            "WHERE reference = %s AND REPLACE(guest_phone, ' ', '') = %s AND status = 'Confirmed' AND visit_date >= CURDATE()",
            (ref, phone),
        )
        conn.commit()
        changed = cur.rowcount
    finally:
        conn.close()
    if not changed:
        return jsonify(error="This booking can’t be cancelled. It may already be cancelled or past."), 400
    return jsonify(status="Cancelled")


if __name__ == "__main__":
    if os.environ.get("WERKZEUG_RUN_MAIN") != "true":
        threading.Timer(1.5, lambda: webbrowser.open("http://127.0.0.1:5000")).start()
    app.run(debug=True)
