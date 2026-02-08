from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS
import sqlite3
import os
from datetime import datetime

app = Flask(__name__, static_folder='.')
CORS(app)

DB_FILE = 'service_connect.db'

# --- DB helpers ---
def sqlite_row_to_dict(cursor, row):
    return {col[0]: row[idx] for idx, col in enumerate(cursor.description)}

def get_conn():
    conn = sqlite3.connect(DB_FILE)
    conn.row_factory = sqlite_row_to_dict
    return conn

def init_db():
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("""
    CREATE TABLE IF NOT EXISTS providers (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        services TEXT NOT NULL,
        location TEXT,
        distance TEXT,
        minCharge REAL,
        phone TEXT,
        email TEXT UNIQUE,
        availability TEXT,
        rating REAL,
        reviews INTEGER,
        description TEXT,
        profileImage TEXT,
        created_at TEXT
    )""")
    cur.execute("""
    CREATE TABLE IF NOT EXISTS clients (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        email TEXT UNIQUE NOT NULL,
        password TEXT NOT NULL,
        created_at TEXT
    )""")
    conn.commit()
    cur.execute("SELECT COUNT(1) as cnt FROM providers")
    cnt = cur.fetchone().get('cnt', 0)
    if cnt == 0:
        seed_providers(conn)
    conn.close()

def seed_providers(conn):
    sample = [
        {
            "name":"Sarah Johnson",
            "services":"pet-walking,pet-sitting",
            "location":"Nairobi",
            "distance":"1.2 km",
            "minCharge":2500,
            "phone":"+254-700-012345",
            "email":"sarah@petcare.co.ke",
            "availability":"available",
            "rating":4.8,
            "reviews":156,
            "description":"Professional pet walker with 5 years experience.",
            "profileImage":"https://ui-avatars.com/api/?name=Sarah+Johnson&background=random"
        },
        {
            "name":"John Doe",
            "services":"house-cleaning,gardening",
            "location":"Mombasa",
            "distance":"3.5 km",
            "minCharge":1500,
            "phone":"+254-700-987654",
            "email":"john@cleaningservices.co.ke",
            "availability":"busy",
            "rating":4.5,
            "reviews":98,
            "description":"Expert in home cleaning and gardening services.",
            "profileImage":"https://ui-avatars.com/api/?name=John+Doe&background=random"
        },
        {
            "name":"Jane Smith",
            "services":"plumbing,electrical",
            "location":"Kisumu",
            "distance":"2.1 km",
            "minCharge":3000,
            "phone":"+254-700-456789",
            "email":"jane@handyman.co.ke",
            "availability":"available",
            "rating":4.9,
            "reviews":120,
            "description":"Certified plumber and electrician with over 10 years of experience.",
            "profileImage":"https://ui-avatars.com/api/?name=Jane+Smith&background=random"
        }
    ]
    cur = conn.cursor()
    for p in sample:
        cur.execute("""
            INSERT INTO providers (name, services, location, distance, minCharge, phone, email, availability, rating, reviews, description, profileImage, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            p['name'], p['services'], p['location'], p['distance'], p['minCharge'],
            p['phone'], p['email'], p['availability'], p['rating'], p['reviews'],
            p['description'], p['profileImage'], datetime.utcnow().isoformat()
        ))
    conn.commit()

def provider_row_to_json(row):
    if not row:
        return None
    row['services'] = [s for s in (row.get('services') or '').split(',') if s]
    row['rating'] = float(row['rating']) if row.get('rating') is not None else None
    row['reviews'] = int(row['reviews']) if row.get('reviews') is not None else 0
    return row

# --- Initialize DB ---
init_db()

# --- Endpoints ---
@app.route('/providers', methods=['GET'])
def get_providers():
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("SELECT * FROM providers ORDER BY id ASC")
    rows = cur.fetchall()
    conn.close()
    providers = [provider_row_to_json(r) for r in rows]
    return jsonify(providers)

@app.route('/providers', methods=['POST'])
def add_provider():
    data = request.json or {}
    if 'name' not in data or 'services' not in data or 'email' not in data:
        return jsonify({'error': 'name, services and email are required'}), 400
    services = data.get('services')
    if isinstance(services, list):
        services_str = ','.join([s.strip().lower().replace(' ', '-') for s in services if s])
    else:
        services_str = ','.join([s.strip().lower().replace(' ', '-') for s in str(services).split(',') if s.strip()])
    conn = get_conn()
    cur = conn.cursor()
    try:
        cur.execute("""
            INSERT INTO providers (name, services, location, distance, minCharge, phone, email, availability, rating, reviews, description, profileImage, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            data.get('name'),
            services_str,
            data.get('location'),
            data.get('distance', ''),
            data.get('minCharge', 0),
            data.get('phone', ''),
            data.get('email'),
            data.get('availability', 'available'),
            data.get('rating', 5.0),
            data.get('reviews', 0),
            data.get('description', ''),
            data.get('profileImage', ''),
            datetime.utcnow().isoformat()
        ))
        conn.commit()
        new_id = cur.lastrowid
        cur.execute("SELECT * FROM providers WHERE id = ?", (new_id,))
        row = cur.fetchone()
        conn.close()
        return jsonify(provider_row_to_json(row)), 201
    except sqlite3.IntegrityError:
        conn.close()
        return jsonify({'error': 'Email already exists'}), 400

@app.route('/providers/<int:provider_id>', methods=['PUT'])
def update_provider(provider_id):
    data = request.json or {}
    allowed = ('name','services','location','distance','minCharge','phone','email','availability','rating','reviews','description','profileImage')
    fields = []
    values = []
    for key in allowed:
        if key in data:
            val = data[key]
            if key == 'services':
                if isinstance(val, list):
                    val = ','.join([s.strip().lower().replace(' ', '-') for s in val if s])
                else:
                    val = ','.join([s.strip().lower().replace(' ', '-') for s in str(val).split(',') if s.strip()])
            fields.append(f"{key} = ?")
            values.append(val)
    if not fields:
        return jsonify({'error': 'No valid fields to update'}), 400
    values.append(provider_id)
    conn = get_conn()
    cur = conn.cursor()
    cur.execute(f"UPDATE providers SET {', '.join(fields)} WHERE id = ?", values)
    conn.commit()
    cur.execute("SELECT * FROM providers WHERE id = ?", (provider_id,))
    updated = cur.fetchone()
    conn.close()
    if not updated:
        return jsonify({'error': 'Provider not found'}), 404
    return jsonify(provider_row_to_json(updated))

@app.route('/providers/<int:provider_id>', methods=['DELETE'])
def delete_provider(provider_id):
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("DELETE FROM providers WHERE id = ?", (provider_id,))
    conn.commit()
    conn.close()
    return jsonify({'success': True})

@app.route('/providers/<int:provider_id>/rate', methods=['POST'])
def rate_provider(provider_id):
    data = request.json or {}
    rating = data.get('rating')
    if rating is None:
        return jsonify({'error': 'rating required'}), 400
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("SELECT * FROM providers WHERE id = ?", (provider_id,))
    p = cur.fetchone()
    if not p:
        conn.close()
        return jsonify({'error': 'Provider not found'}), 404
    old_reviews = int(p.get('reviews') or 0)
    old_rating = float(p.get('rating') or 5.0)
    new_reviews = old_reviews + 1
    new_rating = ((old_rating * old_reviews) + float(rating)) / new_reviews
    cur.execute("UPDATE providers SET reviews = ?, rating = ? WHERE id = ?", (new_reviews, new_rating, provider_id))
    conn.commit()
    cur.execute("SELECT * FROM providers WHERE id = ?", (provider_id,))
    updated = cur.fetchone()
    conn.close()
    return jsonify(provider_row_to_json(updated))

@app.route('/clients', methods=['POST'])
def signup_client():
    data = request.json or {}
    if not data.get('name') or not data.get('email') or not data.get('password'):
        return jsonify({'error': 'name, email and password required'}), 400
    conn = get_conn()
    cur = conn.cursor()
    try:
        cur.execute("INSERT INTO clients (name, email, password, created_at) VALUES (?, ?, ?, ?)",
                    (data['name'], data['email'], data['password'], datetime.utcnow().isoformat()))
        conn.commit()
        client_id = cur.lastrowid
        cur.execute("SELECT id, name, email, created_at FROM clients WHERE id = ?", (client_id,))
        client = cur.fetchone()
        conn.close()
        return jsonify(client), 201
    except sqlite3.IntegrityError:
        conn.close()
        return jsonify({'error': 'Email already registered'}), 400

@app.route('/clients/login', methods=['POST'])
def login_client():
    data = request.json or {}
    email = data.get('email')
    password = data.get('password')
    if not email or not password:
        return jsonify({'error': 'email and password required'}), 400
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("SELECT id, name, email, created_at FROM clients WHERE email = ? AND password = ?", (email, password))
    client = cur.fetchone()
    conn.close()
    if client:
        return jsonify(client)
    return jsonify({'error': 'Invalid credentials'}), 401

# Serve frontend static files
@app.route('/')
def index():
    return send_from_directory('.', 'service.html')

@app.route('/<path:path>')
def static_files(path):
    return send_from_directory('.', path)

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
