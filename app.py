from flask import Flask, render_template, request, redirect, url_for, flash
import sqlite3
from pathlib import Path

app = Flask(__name__)
app.secret_key = "propertyhub2026"

DB_PATH = Path(__file__).parent / "propertyhub.db"


def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_db()

    conn.execute("""
        CREATE TABLE IF NOT EXISTS properties (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            city TEXT NOT NULL,
            category TEXT NOT NULL,
            purpose TEXT NOT NULL,
            price INTEGER NOT NULL,
            bedrooms INTEGER DEFAULT 0,
            bathrooms INTEGER DEFAULT 0,
            image TEXT,
            description TEXT,
            address TEXT,
            status TEXT DEFAULT 'Available'
        )
    """)

    conn.execute("""
        CREATE TABLE IF NOT EXISTS messages (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT,
            email TEXT,
            message TEXT
        )
    """)

    count = conn.execute(
        "SELECT COUNT(*) FROM properties"
    ).fetchone()[0]

    if count == 0:
        conn.executemany("""
            INSERT INTO properties
            (title, city, category, purpose, price, bedrooms,
             bathrooms, image, description, address)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, [
            ("Luxury House", "Multan", "House", "Buy", 25000000,
             5, 4, "", "Beautiful family house", "DHA Multan"),
            ("Modern Apartment", "Lahore", "Apartment", "Rent",
             65000, 2, 2, "", "Modern apartment", "Gulberg Lahore"),
            ("Elegant Villa", "Islamabad", "House", "Buy",
             45000000, 6, 5, "", "Beautiful villa", "F-7 Islamabad")
        ])

    conn.commit()
    conn.close()


@app.route("/")
def home():
    conn = get_db()
    properties = conn.execute(
        "SELECT * FROM properties ORDER BY id DESC LIMIT 6"
    ).fetchall()
    conn.close()
    return render_template("index.html", properties=properties)


@app.route("/about")
def about():
    return render_template("about.html")


@app.route("/properties")
def properties():
    city = request.args.get("city", "")
    purpose = request.args.get("purpose", "")
    category = request.args.get("category", "")

    query = "SELECT * FROM properties WHERE 1=1"
    params = []

    if city:
        query += " AND city = ?"
        params.append(city)

    if purpose:
        query += " AND purpose = ?"
        params.append(purpose)

    if category:
        query += " AND category = ?"
        params.append(category)

    conn = get_db()
    results = conn.execute(query, params).fetchall()
    conn.close()

    return render_template("properties.html", properties=results)


@app.route("/property/<int:property_id>")
def property_details(property_id):
    conn = get_db()
    prop = conn.execute(
        "SELECT * FROM properties WHERE id = ?",
        (property_id,)
    ).fetchone()
    conn.close()

    if prop is None:
        return "Property not found", 404

    return render_template("property_details.html", prop=prop)


@app.route("/cities")
def cities():
    return render_template("cities.html")


@app.route("/agents")
def agents():
    return render_template("agents.html")


@app.route("/contact", methods=["GET", "POST"])
def contact():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip()
        message = request.form.get("message", "").strip()

        if name and email and message:
            conn = get_db()
            conn.execute(
                "INSERT INTO messages (name, email, message) VALUES (?, ?, ?)",
                (name, email, message)
            )
            conn.commit()
            conn.close()
            flash("Message submitted successfully!")
        else:
            flash("Please fill all fields.")

        return redirect(url_for("contact"))

    return render_template("contact.html")


@app.route("/dashboard", methods=["GET", "POST"])
def dashboard():
    conn = get_db()

    if request.method == "POST":
        try:
            title = request.form.get("title", "").strip()
            city = request.form.get("city", "").strip()
            category = request.form.get("category", "House")
            purpose = request.form.get("purpose", "Buy")
            price = int(request.form.get("price", "0"))
            bedrooms = int(request.form.get("bedrooms", "0") or 0)
            bathrooms = int(request.form.get("bathrooms", "0") or 0)
            image = request.form.get("image", "").strip()
            description = request.form.get("description", "").strip()
            address = request.form.get("address", "").strip()

            if not title or not city or price <= 0:
                raise ValueError

            conn.execute("""
                INSERT INTO properties
                (title, city, category, purpose, price, bedrooms,
                 bathrooms, image, description, address)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (title, city, category, purpose, price, bedrooms,
                  bathrooms, image, description, address))

            conn.commit()
            flash("Property added successfully!")

        except (ValueError, TypeError):
            flash("Please enter valid property details.")

        finally:
            conn.close()

        return redirect(url_for("dashboard"))

    property_list = conn.execute(
        "SELECT * FROM properties ORDER BY id DESC"
    ).fetchall()

    messages = conn.execute(
        "SELECT * FROM messages ORDER BY id DESC"
    ).fetchall()

    total = len(property_list)
    available = sum(
        1 for p in property_list if p["status"] == "Available"
    )

    conn.close()

    return render_template(
        "dashboard.html",
        properties=property_list,
        messages=messages,
        total=total,
        available=available
    )


@app.route("/delete/<int:property_id>", methods=["POST"])
def delete_property(property_id):
    conn = get_db()
    conn.execute(
        "DELETE FROM properties WHERE id = ?",
        (property_id,)
    )
    conn.commit()
    conn.close()

    flash("Property deleted successfully!")
    return redirect(url_for("dashboard"))


@app.route("/status/<int:property_id>", methods=["POST"])
def update_status(property_id):
    conn = get_db()

    prop = conn.execute(
        "SELECT status FROM properties WHERE id = ?",
        (property_id,)
    ).fetchone()

    if prop:
        new_status = (
            "Sold" if prop["status"] == "Available" else "Available"
        )
        conn.execute(
            "UPDATE properties SET status = ? WHERE id = ?",
            (new_status, property_id)
        )
        conn.commit()

    conn.close()
    return redirect(url_for("dashboard"))


if __name__ == "__main__":
    init_db()
    app.run(debug=True)