from flask import Flask, request, jsonify, render_template, session, redirect, url_for, send_from_directory, flash
import mysql.connector
from flask_cors import CORS
from werkzeug.security import generate_password_hash, check_password_hash
import pandas as pd
import os

app = Flask(__name__)
app.secret_key = 'your_secret_key'
CORS(app)

def get_db_connection():
    try:
        return mysql.connector.connect(
            host="localhost",
            user="root",
            password="Gowri@123",  
            database="medical_system"
        )
    except mysql.connector.Error as err:
        print(f"Database connection error: {err}")
        return None

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        data = request.form
        email = data.get('email')
        password = data.get('password')

        if not email or not password:
            flash('Email and password are required.', 'danger')
            return render_template('login.html')

        conn = get_db_connection()
        if not conn:
            flash('Database connection failed.', 'danger')
            return render_template('login.html')

        cursor = conn.cursor(dictionary=True)
        query = "SELECT * FROM users WHERE email = %s"
        cursor.execute(query, (email,))
        user = cursor.fetchone()
        cursor.close()
        conn.close()

        if user and check_password_hash(user['password'], password):
            session['user_id'] = user['id']
            # Render a template that shows alert and redirects
            return render_template('login_success.html')
        else:
            flash('Invalid email or password.', 'danger')
    return render_template('login.html')
@app.route('/')
def index():
    return render_template('index.html')  # <-- This renders your home page

@app.route('/signup', methods=['GET', 'POST'])
def signup():
    if request.method == 'POST':
        data = request.form
        email = data.get('email')
        password = data.get('password')

        if not email or not password:
            flash('Email and password are required.', 'danger')
            return render_template('signup.html')

        conn = get_db_connection()
        if not conn:
            flash('Database connection failed.', 'danger')
            return render_template('signup.html')

        cursor = conn.cursor(dictionary=True)
        hashed_password = generate_password_hash(password)

        query = "INSERT INTO users (email, password) VALUES (%s, %s)"
        try:
            cursor.execute(query, (email, hashed_password))
            conn.commit()
            flash('Signup successful! Please log in.', 'success')
            return redirect(url_for('login'))
        except mysql.connector.Error as err:
            if err.errno == 1062:
                flash('Email already exists.', 'danger')
            else:
                flash(f"Error: {err}", 'danger')
        finally:
            cursor.close()
            conn.close()
    return render_template('signup.html')

# Load the dataset once when the server starts
df_diet = pd.read_csv('diet_medicine.csv')
def check_interaction(medicine_name, diet_details):
    medicine_name = medicine_name.lower()
    diet_details = diet_details.lower()
    matches = df_diet[
        (df_diet['Medicine_Name'].str.lower() == medicine_name) &
        (df_diet['Diet'].str.lower().str.contains(diet_details))
    ]
    if not matches.empty:
        results = []
        for index, row in matches.iterrows():
            interaction = row['Interaction_Result']
            suggestion = row.get('Suggestion', 'No suggestion provided.')
            results.append(f"{interaction} — Suggestion: {suggestion}")
        return results
    return None

# Load the diagnosis dataset
df = pd.read_csv('static/datasets/Disease_symptom_and_patient_profile_dataset.csv')
df.columns = df.columns.str.strip()  # Remove any extra spaces in column names

@app.route('/', methods=['GET', 'POST'])
def diagnosis():
    result = []
    symptoms_input = ''
    if request.method == 'POST':
        symptoms_input = request.form.get('symptoms', '')
        symptoms = [s.strip().capitalize() for s in symptoms_input.split(',') if s.strip()]
        possible_diseases = []
        for _, row in df.iterrows():
            match = True
            for symptom in symptoms:
                if symptom in df.columns:
                    if str(row[symptom]).strip().lower() != "yes":
                        match = False
                        break
                else:
                    match = False
                    break
            if match:
                possible_diseases.append(row['Disease'])
        if possible_diseases:
            result = list(set(possible_diseases))
        else:
            result = ["No matching disease found."]
    return render_template('diagnosis.html', result=result, symptoms_input=symptoms_input)

@app.route("/filter_doctors", methods=["POST"])
def filter_doctors():
    data = request.json
    selected_specialties = data.get("specialties", [])

    conn = get_db_connection()
    if not conn:
        return jsonify({"success": False, "message": "Database connection failed."}), 500

    cursor = conn.cursor(dictionary=True)

    try:
        if selected_specialties:
            format_strings = ','.join(['%s'] * len(selected_specialties))
            query = f"SELECT * FROM doctors WHERE specialty IN ({format_strings})"
            cursor.execute(query, selected_specialties)
        else:
            query = "SELECT * FROM doctors"
            cursor.execute(query)

        doctors = cursor.fetchall()
        return jsonify(doctors)
    except mysql.connector.Error as err:
        return jsonify({"success": False, "message": f"Database error: {err}"}), 500
    finally:
        cursor.close()
        conn.close()

@app.route('/find_doctor')
def find_doctor_page():
    return render_template('find_doctor.html')

@app.route('/book_appointment', methods=['POST'])
def book_appointment():
    try:
        data = request.json
        name = data.get('name')
        email = data.get('email')
        date = data.get('date')
        doctor = data.get('doctor')

        if not all([name, email, date, doctor]):
            return jsonify({"status": "error", "message": "All fields are required"}), 400

        conn = get_db_connection()
        if not conn:
            return jsonify({"status": "error", "message": "Database connection failed"}), 500

        cursor = conn.cursor()
        try:
            query = "INSERT INTO appointments (name, email, appointment_date, doctor) VALUES (%s, %s, %s, %s)"
            cursor.execute(query, (name, email, date, doctor))
            conn.commit()
            return jsonify({"status": "success", "message": "Appointment booked successfully!"}), 200
        except mysql.connector.Error as err:
            print(f"Database error: {err}")
            return jsonify({"status": "error", "message": "Failed to book appointment due to a server error."}), 500
        finally:
            cursor.close()
            conn.close()
    except Exception as e:
        print(f"Unexpected error: {e}")
        return jsonify({"status": "error", "message": "An unexpected error occurred."}), 500
@app.route('/checker', methods=['GET', 'POST'])
def checker():
    result = None
    if request.method == 'POST':
        medicine = request.form['medicine_name']
        diet = request.form['diet_details']
        result = check_interaction(medicine, diet)
        print(medicine, diet, result)  # Optional debug
    return render_template('checker.html', result=result)

# --- Shopping Cart and Products Section ---

def get_products():
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT * FROM baby_products")
    products = cursor.fetchall()
    conn.close()
    return products

@app.route('/images/<path:filename>')
def serve_image(filename):
    return send_from_directory(os.path.join(app.root_path, 'images'), filename)

@app.route('/products')
def products():
    products = get_products()
    return render_template('products.html', products=products)

@app.route('/add_to_cart', methods=['POST'])
def add_to_cart():
    item = request.get_json()
    name = item.get('name')
    price = item.get('price')
    quantity = item.get('quantity', 1)
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO cart (product_name, price, quantity) VALUES (%s, %s, %s)",
        (name, price, quantity)
    )
    conn.commit()
    cursor.close()
    conn.close()

    if 'cart' not in session:
        session['cart'] = []

    # Check if product already in cart
    for cart_item in session['cart']:
        if cart_item['name'] == name:
            cart_item['quantity'] += quantity
            break
    else:
        session['cart'].append({
            'name': name,
            'price': price,
            'quantity': quantity
        })

    session.modified = True
    return jsonify({'message': 'Product added to cart!'})
@app.route('/cart')
def cart():
    return render_template('cart.html', cart=session.get('cart', []))

@app.route('/update_cart', methods=['POST'])
def update_cart():
    product_id = int(request.form['product_id'])
    action = request.form['action']
    for item in session.get('cart', []):
        if item['id'] == product_id:
            if action == 'increment':
                item['quantity'] += 1
            elif action == 'decrement' and item['quantity'] > 1:
                item['quantity'] -= 1
            break
    session.modified = True
    return redirect(url_for('cart'))

@app.route('/remove/<int:index>')
def remove(index):
    if 'cart' in session:
        session['cart'].pop(index)
        session.modified = True
    return redirect(url_for('cart'))
@app.route('/baby_care')
def baby_care():
    # If you have a database, fetch only baby care products here
    # products = get_baby_care_products()
    # return render_template('baby_care.html', products=products)
    return render_template('baby_care.html')

if __name__ == '__main__':
    app.run(debug=True)