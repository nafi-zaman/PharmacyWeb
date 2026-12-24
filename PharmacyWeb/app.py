from datetime import datetime, timedelta
from flask import request, session, render_template, redirect, url_for, flash, Flask
import mysql.connector

from db_utils.db_connect import get_db_connection




app = Flask(__name__)
app.secret_key = 'your_secret_key_here'


@app.route('/')
def home():
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    try:

        cursor.execute("""
            SELECT 
                CATEGORY as name, 
                (SELECT GROUP_CONCAT(NAME) FROM MEDICINES m2 
                 WHERE m2.CATEGORY = m1.CATEGORY LIMIT 3) as sample_products,
                COUNT(*) as count 
            FROM MEDICINES m1
            WHERE STOCK > 0 
            GROUP BY CATEGORY 
            ORDER BY count DESC 
            LIMIT 4
        """)
        top_categories = cursor.fetchall()


        cursor.execute("""
            SELECT MEDICINE_ID, NAME, PRICE, STOCK, CATEGORY 
            FROM MEDICINES 
            WHERE STOCK > 0 
            ORDER BY RAND() 
            LIMIT 4
        """)
        recommended_products = cursor.fetchall()

        return render_template('home.html',
                               top_categories=top_categories,
                               recommended_products=recommended_products)

    except Exception as e:
        flash(f"Error loading homepage data: {str(e)}", "danger")
        return render_template('home.html',
                               top_categories=[],
                               recommended_products=[])
    finally:
        cursor.close()
        conn.close()



# --------------- Login Helper ------------------
def login_required(role):
    def wrapper(f):
        from functools import wraps
        @wraps(f)
        def decorated(*args, **kwargs):
            if 'user_id' not in session or session.get('role') != role:
                flash("Unauthorized access", "danger")
                return redirect(url_for('login'))
            return f(*args, **kwargs)
        return decorated
    return wrapper


# --------------- Login / Register -------------
@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        role = request.form['role']
        username = request.form['username'].strip()
        password = request.form['password'].strip()

        conn = get_db_connection()
        if not conn:
            flash("Database connection error", "danger")
            return render_template('login.html')

        cursor = conn.cursor(dictionary=True)

        try:
            if role == 'admin':
                cursor.execute("SELECT ADMIN_ID as user_id, USERNAME, PASSWORD FROM ADMIN WHERE USERNAME=%s", (username,))
            elif role == 'employee':
                cursor.execute("SELECT EMPLOYEE_ID as user_id, NAME as USERNAME, PASSWORD FROM EMPLOYEES WHERE NAME=%s", (username,))
            elif role == 'customer':
                cursor.execute("SELECT CUSTOMER_ID as user_id, NAME as USERNAME, PASSWORD FROM CUSTOMERS WHERE NAME=%s", (username,))
            elif role == 'doctor':
                cursor.execute("SELECT DOCTOR_ID as user_id, USERNAME, PASSWORD FROM DOCTORS WHERE USERNAME=%s", (username,))
            else:
                flash("Invalid role", "danger")
                return render_template('login.html')

            user = cursor.fetchone()

            if user and user['PASSWORD'].strip() == password:
                session['user_id'] = user['user_id']
                session['role'] = role
                session['name'] = user['USERNAME']
                flash("Login successful!", "success")

                # Redirect to the correct dashboard
                return redirect(url_for(f'dashboard_{role}'))
            else:
                flash("Invalid credentials", "danger")

        except Exception as e:
            flash(f"Login error: {str(e)}", "danger")
        finally:
            cursor.close()
            conn.close()

    return render_template('login.html')








@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        try:
            name = request.form['username'].strip()
            password = request.form['password'].strip()
            email = request.form['email'].strip()
            phone = request.form.get('phone', '').strip() or None

            conn = get_db_connection()
            cursor = conn.cursor()


            cursor.execute("""
                INSERT INTO CUSTOMERS (NAME, PASSWORD, EMAIL, PHONE)
                VALUES (%s, %s, %s, %s)
            """, (name, password, email, phone))

            conn.commit()
            flash("Customer registration successful!", "success")
            return redirect(url_for('login'))

        except mysql.connector.Error as err:
            conn.rollback()
            flash(f"Registration failed: {str(err)}", "danger")
            return redirect(url_for('register'))

        except Exception as e:
            conn.rollback() if 'conn' in locals() else None
            flash(f"An error occurred: {str(e)}", "danger")
            return redirect(url_for('register'))

        finally:
            cursor.close() if 'cursor' in locals() else None
            conn.close() if 'conn' in locals() else None

    return render_template('register.html')




@app.route('/logout')
def logout():
    session.clear()
    flash("Logged out successfully", "success")  # changed 'info' to 'success' for green flash
    return redirect(url_for('login'))



# ------------- Dashboards ------------------
@app.route('/dashboard_admin')
def dashboard_admin():
    if session.get('role') != 'admin':
        flash("Unauthorized access", "danger")
        return redirect(url_for('login'))

    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)


    now = datetime.utcnow()
    thirty_days_ago = now - timedelta(days=30)
    date_range_str = f"{thirty_days_ago.strftime('%B %d')} - {now.strftime('%B %d, %Y')}"


    cursor.execute("SELECT COUNT(*) AS total_customers FROM CUSTOMERS")
    total_customers = cursor.fetchone()['total_customers']

    cursor.execute("SELECT COUNT(*) AS total_employees FROM EMPLOYEES")
    total_employees = cursor.fetchone()['total_employees']

    cursor.execute("SELECT COUNT(*) AS total_medicines FROM MEDICINES")
    total_medicines = cursor.fetchone()['total_medicines']


    cursor.execute("SELECT SUM(TOTAL_AMOUNT) AS todays_sales FROM SALES WHERE DATE(SALE_DATE) = CURDATE()")
    todays_sales = cursor.fetchone()['todays_sales'] or 0

    cursor.execute("""
        SELECT 
            (SELECT SUM(TOTAL_AMOUNT) FROM SALES WHERE DATE(SALE_DATE) = CURDATE()) as today,
            (SELECT SUM(TOTAL_AMOUNT) FROM SALES WHERE DATE(SALE_DATE) = DATE_SUB(CURDATE(), INTERVAL 1 DAY)) as yesterday
    """)
    sales_comparison = cursor.fetchone()
    sales_trend = 0
    if sales_comparison['yesterday'] and sales_comparison['yesterday'] > 0:
        sales_trend = round(((sales_comparison['today'] or 0) - sales_comparison['yesterday']) / sales_comparison['yesterday'] * 100, 2)


    cursor.execute("SELECT COUNT(*) AS low_stock FROM MEDICINES WHERE STOCK < 10")
    low_stock = cursor.fetchone()['low_stock']

    cursor.execute("SELECT COUNT(*) AS expired_medicines FROM MEDICINES WHERE EXPIRY_DATE < CURDATE()")
    expired_medicines = cursor.fetchone()['expired_medicines']

    cursor.execute("SELECT COUNT(*) AS expiring_soon FROM MEDICINES WHERE EXPIRY_DATE BETWEEN CURDATE() AND DATE_ADD(CURDATE(), INTERVAL 30 DAY)")
    expiring_soon = cursor.fetchone()['expiring_soon']


    cursor.execute("""
        SELECT DATE(SALE_DATE) as day, SUM(TOTAL_AMOUNT) as total
        FROM SALES
        WHERE SALE_DATE BETWEEN %s AND %s
        GROUP BY day
        ORDER BY day
    """, (thirty_days_ago, now))
    sales_trend_data = cursor.fetchall()
    sales_labels = [row['day'].strftime('%b %d') for row in sales_trend_data]
    sales_data = [float(row['total']) for row in sales_trend_data]


    cursor.execute("""
        SELECT 
            m.NAME,
            SUM(si.QUANTITY) as quantity_sold,
            SUM(si.QUANTITY * si.PRICE) as total_revenue
        FROM SALE_ITEMS si
        JOIN MEDICINES m ON si.MEDICINE_ID = m.MEDICINE_ID
        JOIN SALES s ON si.SALE_ID = s.SALE_ID
        WHERE s.SALE_DATE BETWEEN %s AND %s
        GROUP BY m.MEDICINE_ID
        ORDER BY total_revenue DESC
        LIMIT 5
    """, (thirty_days_ago, now))
    top_products = cursor.fetchall()


    cursor.execute("""
        SELECT S.SALE_ID, C.NAME AS customer, S.TOTAL_AMOUNT, S.SALE_DATE
        FROM SALES S
        JOIN CUSTOMERS C ON S.CUSTOMER_ID = C.CUSTOMER_ID
        ORDER BY S.SALE_DATE DESC LIMIT 5
    """)
    recent_sales = cursor.fetchall()

    cursor.close()
    conn.close()

    return render_template('dashboard_admin.html',
                           now=now,
                           date_range_str=date_range_str,
                           total_customers=total_customers,
                           total_employees=total_employees,
                           total_medicines=total_medicines,
                           todays_sales=todays_sales,
                           sales_trend=sales_trend,
                           low_stock=low_stock,
                           expired_medicines=expired_medicines,
                           expiring_soon=expiring_soon,
                           sales_labels=sales_labels,
                           sales_data=sales_data,
                           top_products=top_products,
                           recent_sales=recent_sales)


@app.route('/dashboard_employee')
def dashboard_employee():
    if session.get('role') != 'employee':
        flash("Unauthorized access", "danger")
        return redirect(url_for('login'))

    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    employee_id = session.get('user_id')


    cursor.execute("""
        SELECT COUNT(*) AS sales_count, SUM(TOTAL_AMOUNT) AS total_sales
        FROM SALES
        WHERE EMPLOYEE_ID = %s AND DATE(SALE_DATE) = CURDATE()
    """, (employee_id,))
    result = cursor.fetchone()
    sales_count = result['sales_count']
    total_sales = result['total_sales'] or 0


    cursor.execute("""
        SELECT M.NAME, L.CHANGE_TYPE, L.QUANTITY, L.TIMESTAMP
        FROM INVENTORY_LOGS L
        JOIN MEDICINES M ON L.MEDICINE_ID = M.MEDICINE_ID
        WHERE L.EMPLOYEE_ID = %s
        ORDER BY L.TIMESTAMP DESC
        LIMIT 5
    """, (employee_id,))
    logs = cursor.fetchall()

    cursor.close()
    conn.close()

    return render_template('dashboard_employee.html',
                           sales_count=sales_count,
                           total_sales=total_sales,
                           logs=logs)



@app.route('/dashboard_customer')
def dashboard_customer():
    if session.get('role') != 'customer':
        flash("Unauthorized access", "danger")
        return redirect(url_for('login'))

    customer_id = session.get('user_id')

    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)


    cursor.execute("""
        SELECT SALE_DATE, TOTAL_AMOUNT
        FROM SALES
        WHERE CUSTOMER_ID = %s
        ORDER BY SALE_DATE DESC LIMIT 1
    """, (customer_id,))
    last_purchase = cursor.fetchone()


    cursor.execute("""
        SELECT COUNT(*) AS total_sales, SUM(TOTAL_AMOUNT) AS total_spent
        FROM SALES
        WHERE CUSTOMER_ID = %s
    """, (customer_id,))
    stats = cursor.fetchone()


    cursor.execute("""
        SELECT COUNT(*) AS total_prescriptions
        FROM PRESCRIPTIONS P
        JOIN SALES S ON P.SALE_ID = S.SALE_ID
        WHERE S.CUSTOMER_ID = %s
    """, (customer_id,))
    total_prescriptions = cursor.fetchone()['total_prescriptions']

    cursor.close()
    conn.close()

    return render_template('dashboard_customer.html',
                           last_purchase=last_purchase,
                           stats=stats,
                           total_prescriptions=total_prescriptions)



# ------------- Inventory -------------------


@app.route('/inventory', methods=['GET', 'POST'])
def inventory():
    if session.get('role') not in ['admin', 'employee']:
        flash("Unauthorized access", "danger")
        return redirect(url_for('login'))

    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)


    if request.method == 'POST' and 'add_medicine' in request.form:
        name = request.form['name']
        manufacturer = request.form['manufacturer']
        expiry_date = request.form['expiry_date'] or None
        stock = request.form['stock']
        price = request.form['price']

        cursor.execute("""
            INSERT INTO MEDICINES (NAME, MANUFACTURER, EXPIRY_DATE, STOCK, PRICE)
            VALUES (%s, %s, %s, %s, %s)
        """, (name, manufacturer, expiry_date, stock, price))
        conn.commit()
        flash("Medicine added successfully!", "success")


    search = request.args.get('search', '').strip()
    filter_status = request.args.get('filter', 'all')


    conditions = []
    params = []

    if search:
        conditions.append("(NAME LIKE %s OR MANUFACTURER LIKE %s)")
        like_search = f"%{search}%"
        params.extend([like_search, like_search])

    if filter_status == 'expired':
        conditions.append("EXPIRY_DATE < CURDATE()")
    elif filter_status == 'lowstock':
        conditions.append("STOCK < 10")

    where_clause = ''
    if conditions:
        where_clause = "WHERE " + " AND ".join(conditions)

    query = f"SELECT * FROM MEDICINES {where_clause} ORDER BY NAME ASC"
    cursor.execute(query, params)
    medicines = cursor.fetchall()


    cursor.execute("""
        SELECT L.LOG_ID, M.NAME AS medicine_name, E.NAME AS employee_name, L.CHANGE_TYPE, L.QUANTITY, L.TIMESTAMP
        FROM INVENTORY_LOGS L
        JOIN MEDICINES M ON L.MEDICINE_ID = M.MEDICINE_ID
        JOIN EMPLOYEES E ON L.EMPLOYEE_ID = E.EMPLOYEE_ID
        ORDER BY L.TIMESTAMP DESC
        LIMIT 10
    """)
    logs = cursor.fetchall()

    cursor.close()
    conn.close()

    return render_template('inventory.html',
                           medicines=medicines,
                           logs=logs,
                           now=datetime.utcnow,
                           search=search,
                           filter_status=filter_status)


@app.route('/delete_medicine/<int:medicine_id>', methods=['POST'])
def delete_medicine(medicine_id):
    if session.get('role') != 'admin':
        flash("Only admin can delete medicines", "danger")
        return redirect(url_for('inventory'))

    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM MEDICINES WHERE MEDICINE_ID = %s", (medicine_id,))
    conn.commit()
    flash("Medicine deleted successfully", "success")
    return redirect(url_for('inventory'))


@app.route('/edit_medicine/<int:medicine_id>', methods=['GET', 'POST'])
def edit_medicine(medicine_id):
    if session.get('role') not in ['admin', 'employee']:
        flash("Unauthorized access", "danger")
        return redirect(url_for('login'))

    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    if request.method == 'POST':
        name = request.form['name']
        manufacturer = request.form['manufacturer']
        expiry_date = request.form['expiry_date'] or None
        stock = request.form['stock']
        price = request.form['price']

        cursor.execute("""
            UPDATE MEDICINES
            SET NAME=%s, MANUFACTURER=%s, EXPIRY_DATE=%s, STOCK=%s, PRICE=%s
            WHERE MEDICINE_ID=%s
        """, (name, manufacturer, expiry_date, stock, price, medicine_id))
        conn.commit()
        flash("Medicine updated successfully!", "success")
        return redirect(url_for('inventory'))

    cursor.execute("SELECT * FROM MEDICINES WHERE MEDICINE_ID = %s", (medicine_id,))
    medicine = cursor.fetchone()

    cursor.close()
    conn.close()

    if not medicine:
        flash("Medicine not found.", "danger")
        return redirect(url_for('inventory'))

    return render_template("edit_medicine.html", medicine=medicine)




# ------------- Sales -------------------
@app.route('/sales', methods=['GET', 'POST'])
def sales():
    if 'role' not in session or session['role'] not in ['admin', 'employee']:
        flash("Unauthorized", "danger")
        return redirect(url_for('login'))

    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    if request.method == 'POST':
        try:

            prescription_id = request.form.get('prescription_id')
            customer_id = request.form['customer_id']
            employee_id = session['user_id']
            medicine_ids = request.form.getlist('medicine_id')
            quantities = request.form.getlist('quantity')


            total_amount = 0
            medicine_data = []

            for med_id, qty in zip(medicine_ids, quantities):
                cursor.execute("SELECT PRICE, STOCK, NAME FROM MEDICINES WHERE MEDICINE_ID = %s", (med_id,))
                med = cursor.fetchone()
                qty = int(qty)

                if med['STOCK'] < qty:
                    flash(f"Insufficient stock for {med['NAME']}", "danger")
                    return redirect(url_for('sales'))

                total_amount += med['PRICE'] * qty
                medicine_data.append((med_id, qty, med['PRICE']))


            cursor.execute("""
                INSERT INTO SALES (CUSTOMER_ID, EMPLOYEE_ID, TOTAL_AMOUNT, SALE_DATE)
                VALUES (%s, %s, %s, NOW())
            """, (customer_id, employee_id, total_amount))
            sale_id = cursor.lastrowid


            for med_id, qty, price in medicine_data:
                cursor.execute("""
                    INSERT INTO SALE_ITEMS (SALE_ID, MEDICINE_ID, QUANTITY, PRICE)
                    VALUES (%s, %s, %s, %s)
                """, (sale_id, med_id, qty, price))


                cursor.execute("""
                    UPDATE MEDICINES SET STOCK = STOCK - %s
                    WHERE MEDICINE_ID = %s
                """, (qty, med_id))


            if prescription_id and prescription_id != 'None':
                cursor.execute("""
                    UPDATE PRESCRIPTIONS
                    SET SALE_ID = %s, STATUS = 'FULFILLED'
                    WHERE PRESCRIPTION_ID = %s
                """, (sale_id, prescription_id))

            conn.commit()
            flash("Sale completed successfully!", "success")
            return redirect(url_for('invoice', sale_id=sale_id))

        except Exception as e:
            conn.rollback()
            flash(f"Error processing sale: {str(e)}", "danger")
            return redirect(url_for('sales'))
        finally:
            cursor.close()
            conn.close()


    try:

        prescription_id = request.args.get('prescription_id')
        prefill_data = {}

        if prescription_id:
            cursor.execute("""
                SELECT p.CUSTOMER_ID, p.MEDICINE_ID, p.QUANTITY, 
                       c.NAME AS customer_name, m.NAME AS medicine_name,
                       m.PRICE, m.STOCK
                FROM PRESCRIPTIONS p
                JOIN CUSTOMERS c ON p.CUSTOMER_ID = c.CUSTOMER_ID
                JOIN MEDICINES m ON p.MEDICINE_ID = m.MEDICINE_ID
                WHERE p.PRESCRIPTION_ID = %s AND p.STATUS = 'PENDING'
            """, (prescription_id,))
            prefill_data = cursor.fetchone()


        cursor.execute("""
            SELECT 
                s.SALE_ID, 
                s.SALE_DATE, 
                s.TOTAL_AMOUNT,
                COALESCE(c.NAME, 'Unknown Customer') AS CUSTOMER_NAME,
                COALESCE(e.NAME, 'Unknown Employee') AS EMPLOYEE_NAME
            FROM SALES s
            LEFT JOIN CUSTOMERS c ON s.CUSTOMER_ID = c.CUSTOMER_ID
            LEFT JOIN EMPLOYEES e ON s.EMPLOYEE_ID = e.EMPLOYEE_ID
            ORDER BY s.SALE_DATE DESC
            LIMIT 20
        """)
        recent_sales = cursor.fetchall()


        cursor.execute("SELECT CUSTOMER_ID, NAME FROM CUSTOMERS ORDER BY NAME")
        customers = cursor.fetchall()

        cursor.execute("SELECT MEDICINE_ID, NAME, STOCK, PRICE FROM MEDICINES WHERE STOCK > 0 ORDER BY NAME")
        medicines = cursor.fetchall()

        return render_template('sales.html',
                               customers=customers,
                               medicines=medicines,
                               prescription_id=prescription_id,
                               prefill_data=prefill_data,
                               sales=recent_sales)

    except Exception as e:
        flash(f"Error loading sales data: {str(e)}", "danger")
        return redirect(url_for('dashboard_employee'))
    finally:
        cursor.close()
        conn.close()


# ------------- Purchases -------------------
@app.route('/purchases', methods=['GET', 'POST'])
def purchases():
    if 'role' not in session or session['role'] not in ['admin', 'employee']:
        flash("Unauthorized", "danger")
        return redirect(url_for('login'))

    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    if request.method == 'POST':
        supplier_id = request.form['supplier_id']
        medicine_id = request.form['medicine_id']
        quantity = int(request.form['quantity'])
        employee_id = session['user_id']

        cursor.execute("INSERT INTO PURCHASES (SUPPLIER_ID, MEDICINE_ID, EMPLOYEE_ID, QUANTITY) VALUES (%s, %s, %s, %s)",
                       (supplier_id, medicine_id, employee_id, quantity))
        cursor.execute("UPDATE MEDICINES SET STOCK = STOCK + %s WHERE MEDICINE_ID = %s", (quantity, medicine_id))
        conn.commit()
        flash("Purchase recorded", "success")

    cursor.execute("SELECT SUPPLIER_ID, NAME FROM SUPPLIERS")
    suppliers = cursor.fetchall()
    cursor.execute("SELECT MEDICINE_ID, NAME FROM MEDICINES")
    medicines = cursor.fetchall()
    cursor.execute("""
        SELECT P.PURCHASE_ID, P.PURCHASE_DATE, S.NAME AS SUPPLIER_NAME, M.NAME AS MEDICINE_NAME,
               P.QUANTITY, E.NAME AS EMPLOYEE_NAME
        FROM PURCHASES P
        LEFT JOIN SUPPLIERS S ON P.SUPPLIER_ID = S.SUPPLIER_ID
        LEFT JOIN MEDICINES M ON P.MEDICINE_ID = M.MEDICINE_ID
        LEFT JOIN EMPLOYEES E ON P.EMPLOYEE_ID = E.EMPLOYEE_ID
        ORDER BY P.PURCHASE_DATE DESC LIMIT 10
    """)
    purchases = cursor.fetchall()

    cursor.close()
    conn.close()


    return render_template('purchases.html', suppliers=suppliers, medicines=medicines, purchases=purchases)


# ------------- Prescriptions -------------------
@app.route('/prescriptions')
def prescriptions():
    if 'role' not in session:
        flash("Please login", "danger")
        return redirect(url_for('login'))

    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    try:
        if session['role'] == 'customer':
            query = """
                SELECT 
                    p.PRESCRIPTION_ID,
                    p.DATE_ISSUED,
                    p.NOTES,
                    p.QUANTITY,
                    p.STATUS,
                    p.SALE_ID,
                    d.NAME AS DOCTOR_NAME,
                    m.NAME AS MEDICINE_NAME,
                    c.NAME AS CUSTOMER_NAME,
                    s.TOTAL_AMOUNT
                FROM PRESCRIPTIONS p
                JOIN DOCTORS d ON p.DOCTOR_ID = d.DOCTOR_ID
                JOIN MEDICINES m ON p.MEDICINE_ID = m.MEDICINE_ID
                JOIN CUSTOMERS c ON p.CUSTOMER_ID = c.CUSTOMER_ID
                LEFT JOIN SALES s ON p.SALE_ID = s.SALE_ID
                WHERE p.CUSTOMER_ID = %s
                ORDER BY p.DATE_ISSUED DESC
            """
            params = (session['user_id'],)
        elif session['role'] == 'doctor':
            query = """
                SELECT 
                    p.PRESCRIPTION_ID,
                    p.DATE_ISSUED,
                    p.NOTES,
                    p.QUANTITY,
                    p.STATUS,
                    p.SALE_ID,
                    d.NAME AS DOCTOR_NAME,
                    m.NAME AS MEDICINE_NAME,
                    c.NAME AS CUSTOMER_NAME
                FROM PRESCRIPTIONS p
                JOIN DOCTORS d ON p.DOCTOR_ID = d.DOCTOR_ID
                JOIN MEDICINES m ON p.MEDICINE_ID = m.MEDICINE_ID
                JOIN CUSTOMERS c ON p.CUSTOMER_ID = c.CUSTOMER_ID
                WHERE p.DOCTOR_ID = %s
                ORDER BY p.DATE_ISSUED DESC
            """
            params = (session['user_id'],)
        else:  # admin or employee
            query = """
                SELECT 
                    p.PRESCRIPTION_ID,
                    p.DATE_ISSUED,
                    p.NOTES,
                    p.QUANTITY,
                    p.STATUS,
                    p.SALE_ID,
                    d.NAME AS DOCTOR_NAME,
                    m.NAME AS MEDICINE_NAME,
                    c.NAME AS CUSTOMER_NAME,
                    s.TOTAL_AMOUNT,
                    e.NAME AS EMPLOYEE_NAME
                FROM PRESCRIPTIONS p
                JOIN DOCTORS d ON p.DOCTOR_ID = d.DOCTOR_ID
                JOIN MEDICINES m ON p.MEDICINE_ID = m.MEDICINE_ID
                JOIN CUSTOMERS c ON p.CUSTOMER_ID = c.CUSTOMER_ID
                LEFT JOIN SALES s ON p.SALE_ID = s.SALE_ID
                LEFT JOIN EMPLOYEES e ON s.EMPLOYEE_ID = e.EMPLOYEE_ID
                ORDER BY p.DATE_ISSUED DESC
            """
            params = ()

        cursor.execute(query, params)
        prescriptions = cursor.fetchall()

        return render_template("prescriptions.html",
                               prescriptions=prescriptions,
                               role=session['role'])

    except Exception as e:
        flash(f"Error loading prescriptions: {str(e)}", "danger")
        return redirect(url_for('dashboard_' + session['role']))
    finally:
        cursor.close()
        conn.close()



# ------------- Reports (Admin Only) -------------------
@app.route('/reports')
@login_required('admin')
def reports():
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    cursor.execute("""
        SELECT MONTH(SALE_DATE) as month, SUM(TOTAL_AMOUNT) as total_sales
        FROM SALES WHERE YEAR(SALE_DATE) = YEAR(CURDATE())
        GROUP BY MONTH(SALE_DATE)
    """)
    sales_report = cursor.fetchall()

    cursor.execute("SELECT NAME, STOCK FROM MEDICINES WHERE STOCK < 10")
    low_stock = cursor.fetchall()

    cursor.execute("""
        SELECT S.NAME AS supplier_name, SUM(P.QUANTITY) AS total_purchased
        FROM PURCHASES P JOIN SUPPLIERS S ON P.SUPPLIER_ID = S.SUPPLIER_ID
        GROUP BY S.SUPPLIER_ID
    """)
    purchases_report = cursor.fetchall()

    cursor.close()
    conn.close()

    return render_template("reports.html",
                           sales_report=sales_report,
                           low_stock=low_stock,
                           purchases_report=purchases_report)




@app.route('/invoice/<int:sale_id>')
def invoice(sale_id):
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    cursor.execute("""
        SELECT S.SALE_ID, S.SALE_DATE, S.TOTAL_AMOUNT,
               C.NAME AS CUSTOMER_NAME, E.NAME AS EMPLOYEE_NAME
        FROM SALES S
        LEFT JOIN CUSTOMERS C ON S.CUSTOMER_ID = C.CUSTOMER_ID
        LEFT JOIN EMPLOYEES E ON S.EMPLOYEE_ID = E.EMPLOYEE_ID
        WHERE S.SALE_ID = %s
    """, (sale_id,))
    sale = cursor.fetchone()

    if not sale:
        flash("Invoice not found.", "danger")
        cursor.close()
        conn.close()
        return redirect(url_for('dashboard_customer' if session.get('role')=='customer' else 'dashboard_admin'))

    cursor.execute("""
        SELECT SI.QUANTITY, SI.PRICE, M.NAME AS MEDICINE_NAME
        FROM SALE_ITEMS SI
        JOIN MEDICINES M ON SI.MEDICINE_ID = M.MEDICINE_ID
        WHERE SI.SALE_ID = %s
    """, (sale_id,))
    items = cursor.fetchall()

    cursor.close()
    conn.close()

    return render_template("invoice.html", sale=sale, items=items)



@app.route('/users')
def users():
    if 'role' not in session or session['role'] != 'admin':
        flash("Unauthorized access", "danger")
        return redirect(url_for('login'))

    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    # Fetch customers only
    cursor.execute("SELECT CUSTOMER_ID, NAME, PHONE, EMAIL FROM CUSTOMERS")
    customers = cursor.fetchall()

    cursor.close()
    conn.close()
    return render_template('users.html', customers=customers)

# Add Employee
@app.route('/add_employee', methods=['GET', 'POST'])
def add_employee():
    if 'role' not in session or session['role'] != 'admin':
        flash("Unauthorized", "danger")
        return redirect(url_for('login'))
    if request.method == 'POST':
        name = request.form['name']
        role = request.form['role']
        phone = request.form['phone']
        email = request.form['email']
        password = request.form['password']

        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute(
            "INSERT INTO EMPLOYEES (NAME, ROLE, PHONE, EMAIL, PASSWORD) VALUES (%s, %s, %s, %s, %s)",
            (name, role, phone, email, password)
        )
        conn.commit()
        cursor.close()
        conn.close()
        flash("Employee added successfully", "success")
        return redirect(url_for('users'))
    return render_template('add_employee.html')

# Edit Employee
@app.route('/edit_employee/<int:employee_id>', methods=['GET', 'POST'])
def edit_employee(employee_id):
    if 'role' not in session or session['role'] != 'admin':
        flash("Unauthorized", "danger")
        return redirect(url_for('login'))

    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    if request.method == 'POST':
        name = request.form['name']
        role = request.form['role']
        phone = request.form['phone']
        email = request.form['email']
        password = request.form['password']

        if password:
            cursor.execute(
                "UPDATE EMPLOYEES SET NAME=%s, ROLE=%s, PHONE=%s, EMAIL=%s, PASSWORD=%s WHERE EMPLOYEE_ID=%s",
                (name, role, phone, email, password, employee_id)
            )
        else:
            cursor.execute(
                "UPDATE EMPLOYEES SET NAME=%s, ROLE=%s, PHONE=%s, EMAIL=%s WHERE EMPLOYEE_ID=%s",
                (name, role, phone, email, employee_id)
            )
        conn.commit()
        flash("Employee updated successfully", "success")
        cursor.close()
        conn.close()
        return redirect(url_for('employees_admin'))  # Updated redirect

    cursor.execute("SELECT * FROM EMPLOYEES WHERE EMPLOYEE_ID=%s", (employee_id,))
    employee = cursor.fetchone()
    cursor.close()
    conn.close()

    if employee is None:
        flash("Employee not found", "danger")
        return redirect(url_for('employees_admin'))

    return render_template('edit_employee.html', employee=employee)



# Delete Employee
@app.route('/delete_employee/<int:employee_id>', methods=['POST'])
def delete_employee(employee_id):
    if 'role' not in session or session['role'] != 'admin':
        flash("Unauthorized", "danger")
        return redirect(url_for('login'))

    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM EMPLOYEES WHERE EMPLOYEE_ID=%s", (employee_id,))
    conn.commit()
    cursor.close()
    conn.close()
    flash("Employee deleted successfully", "success")
    return redirect(url_for('employees_admin'))


@app.route('/admin/employees')
def employees_admin():
    if 'user_id' not in session or session.get('role') != 'admin':
        flash("Unauthorized access", "danger")
        return redirect(url_for('login'))

    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT EMPLOYEE_ID, NAME, ROLE, PHONE, EMAIL FROM EMPLOYEES")
    employees = cursor.fetchall()
    cursor.close()
    conn.close()
    return render_template('employees_admin.html', employees=employees)

@app.route('/admin/employees/add', methods=['POST'])
def add_employee_admin():
    if 'user_id' not in session or session.get('role') != 'admin':
        flash("Unauthorized access", "danger")
        return redirect(url_for('login'))

    name = request.form['name']
    role = request.form['role']
    phone = request.form['phone']
    email = request.form['email']
    password = request.form['password']

    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO EMPLOYEES (NAME, ROLE, PHONE, EMAIL, PASSWORD) VALUES (%s, %s, %s, %s, %s)",
        (name, role, phone, email, password)
    )
    conn.commit()
    cursor.close()
    conn.close()
    flash("Employee added successfully", "success")
    return redirect(url_for('employees_admin'))



# Add Customer
@app.route('/add_customer', methods=['GET', 'POST'])
def add_customer():
    if 'role' not in session or session['role'] != 'admin':
        flash("Unauthorized", "danger")
        return redirect(url_for('login'))
    if request.method == 'POST':
        name = request.form['name']
        phone = request.form['phone']
        email = request.form['email']

        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute(
            "INSERT INTO CUSTOMERS (NAME, PHONE, EMAIL) VALUES (%s, %s, %s)",
            (name, phone, email)
        )
        conn.commit()
        cursor.close()
        conn.close()
        flash("Customer added successfully", "success")
        return redirect(url_for('users'))
    return render_template('add_customer.html')



@app.route('/customers/delete/<int:customer_id>', methods=['POST'])
def delete_customer(customer_id):
    if 'role' not in session or session['role'] != 'admin':
        flash("Unauthorized access", "danger")
        return redirect(url_for('login'))

    conn = get_db_connection()
    cursor = conn.cursor()

    try:

        cursor.execute("SELECT COUNT(*) FROM SALES WHERE CUSTOMER_ID = %s", (customer_id,))
        if cursor.fetchone()[0] > 0:
            flash("Cannot delete customer with existing sales records", "danger")
            return redirect(url_for('users'))

        cursor.execute("SELECT COUNT(*) FROM PRESCRIPTIONS WHERE CUSTOMER_ID = %s", (customer_id,))
        if cursor.fetchone()[0] > 0:
            flash("Cannot delete customer with existing prescriptions", "danger")
            return redirect(url_for('users'))

        cursor.execute("SELECT COUNT(*) FROM APPOINTMENTS WHERE CUSTOMER_ID = %s", (customer_id,))
        if cursor.fetchone()[0] > 0:
            flash("Cannot delete customer with existing appointments", "danger")
            return redirect(url_for('users'))


        cursor.execute("DELETE FROM CUSTOMERS WHERE CUSTOMER_ID = %s", (customer_id,))
        conn.commit()
        flash("Customer deleted successfully", "success")
    except Exception as e:
        conn.rollback()
        flash(f"Error deleting customer: {str(e)}", "danger")
    finally:
        cursor.close()
        conn.close()

    return redirect(url_for('users'))





#order:
@app.route('/order', methods=['GET', 'POST'])
def order():
    if 'role' not in session or session['role'] != 'customer':
        flash("Unauthorized", "danger")
        return redirect(url_for('login'))

    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    if request.method == 'POST':
        customer_id = session['user_id']
        selected_ids = request.form.getlist('medicine_id')

        total_amount = 0
        valid = True
        medicine_orders = []


        for med_id in selected_ids:
            qty_input = request.form.get(f'quantity_{med_id}', '1')
            try:
                qty = int(qty_input)
            except ValueError:
                flash("Invalid quantity input.", "danger")
                valid = False
                break

            cursor.execute("SELECT PRICE, STOCK FROM MEDICINES WHERE MEDICINE_ID=%s", (med_id,))
            med = cursor.fetchone()
            if not med or med['STOCK'] < qty:
                flash(f"Insufficient stock for medicine ID {med_id}.", "danger")
                valid = False
                break

            total_amount += med['PRICE'] * qty
            medicine_orders.append((med_id, qty, med['PRICE']))

        if valid:
            cursor.execute("INSERT INTO SALES (CUSTOMER_ID, EMPLOYEE_ID, TOTAL_AMOUNT) VALUES (%s, NULL, %s)",
                           (customer_id, total_amount))
            sale_id = cursor.lastrowid

            for med_id, qty, price in medicine_orders:
                cursor.execute("INSERT INTO SALE_ITEMS (SALE_ID, MEDICINE_ID, QUANTITY, PRICE) VALUES (%s, %s, %s, %s)",
                               (sale_id, med_id, qty, price))
                cursor.execute("UPDATE MEDICINES SET STOCK = STOCK - %s WHERE MEDICINE_ID = %s", (qty, med_id))

            conn.commit()
            cursor.close()
            conn.close()
            flash("Order placed successfully!", "success")
            return redirect(url_for('invoice', sale_id=sale_id))  # ✅ Redirect to invoice


    cursor.execute("SELECT MEDICINE_ID, NAME, STOCK, PRICE FROM MEDICINES WHERE STOCK > 0")
    medicines = cursor.fetchall()

    cursor.close()
    conn.close()
    return render_template('order.html', medicines=medicines)



#doctors:
# Doctors Admin Routes
@app.route('/doctors', methods=['GET', 'POST'])
@login_required('admin')
def doctors():
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    if request.method == 'POST':
        name = request.form['name']
        specialty = request.form['specialty']
        phone = request.form['phone']

        cursor.execute(
            "INSERT INTO DOCTORS (NAME, SPECIALTY, PHONE) VALUES (%s, %s, %s)",
            (name, specialty, phone)
        )
        conn.commit()
        flash("Doctor added successfully", "success")
        return redirect(url_for('doctors'))

    cursor.execute("SELECT DOCTOR_ID, NAME, SPECIALTY, PHONE FROM DOCTORS")
    doctors = cursor.fetchall()
    cursor.close()
    conn.close()

    return render_template('doctors_admin.html', doctors=doctors)



#doctor_customer
@app.route('/customer/doctors', methods=['GET'])
@login_required('customer')
def customer_doctors():
    search = request.args.get('search', '').strip()
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    if search:
        cursor.execute("""
            SELECT DOCTOR_ID, NAME, SPECIALTY, PHONE 
            FROM DOCTORS 
            WHERE NAME LIKE %s OR SPECIALTY LIKE %s
            ORDER BY NAME
        """, (f"%{search}%", f"%{search}%"))
    else:
        cursor.execute("SELECT DOCTOR_ID, NAME, SPECIALTY, PHONE FROM DOCTORS ORDER BY NAME")

    doctors = cursor.fetchall()
    cursor.close()
    conn.close()

    return render_template('doctors_customer.html',
                           doctors=doctors,
                           search=search)




@app.route('/doctors/delete/<int:doctor_id>', methods=['POST'])
def delete_doctor(doctor_id):
    if 'role' not in session or session['role'] != 'admin':
        flash("Unauthorized access", "danger")
        return redirect(url_for('login'))

    conn = get_db_connection()
    cursor = conn.cursor()

    try:

        cursor.execute("SELECT COUNT(*) FROM APPOINTMENTS WHERE DOCTOR_ID = %s", (doctor_id,))
        if cursor.fetchone()[0] > 0:
            flash("Cannot delete doctor with existing appointments", "danger")
            return redirect(url_for('doctors'))

        cursor.execute("SELECT COUNT(*) FROM PRESCRIPTIONS WHERE DOCTOR_ID = %s", (doctor_id,))
        if cursor.fetchone()[0] > 0:
            flash("Cannot delete doctor with existing prescriptions", "danger")
            return redirect(url_for('doctors'))


        cursor.execute("DELETE FROM DOCTORS WHERE DOCTOR_ID = %s", (doctor_id,))
        conn.commit()
        flash("Doctor deleted successfully", "success")
    except Exception as e:
        conn.rollback()
        flash(f"Error deleting doctor: {str(e)}", "danger")
    finally:
        cursor.close()
        conn.close()

    return redirect(url_for('doctors'))

@app.route('/request_prescription', methods=['POST'])
def request_prescription():
    if 'role' not in session or session['role'] != 'customer':
        flash("Unauthorized access", "danger")
        return redirect(url_for('login'))

    doctor_id = request.form.get('doctor_id')
    notes = request.form.get('notes')

    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO PRESCRIPTIONS (SALE_ID, DOCTOR_ID, NOTES, DATE_ISSUED)
        VALUES (NULL, %s, %s, CURDATE())
    """, (doctor_id, notes))
    conn.commit()
    cursor.close()
    conn.close()

    flash("Your request has been submitted to the doctor.", "success")
    return redirect(url_for('doctors'))

@app.route('/appointments', methods=['GET'])
def view_appointments():
    if 'role' not in session:
        return redirect(url_for('login'))

    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    if session['role'] == 'employee':
        cursor.execute("""
        SELECT 
            A.APPOINTMENT_ID,
            A.NOTES,
            A.STATUS,
            A.APPOINTMENT_DATE,
            A.REQUEST_DATE,
            A.REJECTION_REASON,
            C.NAME AS CUSTOMER_NAME,
            D.NAME AS DOCTOR_NAME,
            D.SPECIALTY AS DOCTOR_SPECIALTY,
            E.NAME AS EMPLOYEE_NAME
        FROM APPOINTMENTS A
        JOIN CUSTOMERS C ON A.CUSTOMER_ID = C.CUSTOMER_ID
        JOIN DOCTORS D ON A.DOCTOR_ID = D.DOCTOR_ID
        LEFT JOIN EMPLOYEES E ON A.EMPLOYEE_ID = E.EMPLOYEE_ID
        ORDER BY A.REQUEST_DATE DESC
    """)

        appointments = cursor.fetchall()
        cursor.close()
        conn.close()
        return render_template('appointments_employee.html', appointments=appointments)

    elif session['role'] == 'customer':
        customer_id = session['user_id']
        cursor.execute("""
            SELECT 
                A.NOTES,
                A.STATUS,
                A.APPOINTMENT_DATE,
                A.REQUEST_DATE,
                A.REJECTION_REASON,
                D.NAME AS DOCTOR_NAME
            FROM APPOINTMENTS A
            JOIN DOCTORS D ON A.DOCTOR_ID = D.DOCTOR_ID
            WHERE A.CUSTOMER_ID = %s
            ORDER BY A.REQUEST_DATE DESC
        """, (customer_id,))
        appointments = cursor.fetchall()
        cursor.close()
        conn.close()
        return render_template('appointments_customer.html', appointments=appointments)


@app.route('/request_appointment', methods=['POST'])
@login_required('customer')
def request_appointment():
    doctor_id = request.form['doctor_id']
    notes = request.form['notes']
    customer_id = session['user_id']

    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("""
            INSERT INTO APPOINTMENTS 
            (CUSTOMER_ID, DOCTOR_ID, NOTES, STATUS, REQUEST_DATE)
            VALUES (%s, %s, %s, 'Pending', NOW())
        """, (customer_id, doctor_id, notes))
        conn.commit()
        flash("Appointment requested successfully!", "success")
    except Exception as e:
        conn.rollback()
        flash(f"Error: {str(e)}", "danger")
    finally:
        cursor.close()
        conn.close()

    return redirect(url_for('customer_doctors'))

@app.route('/handle_appointment', methods=['POST'])
def handle_appointment():
    if session.get('role') != 'employee':
        return redirect(url_for('login'))

    appointment_id = request.form.get('appointment_id')
    action = request.form.get('action')
    employee_id = session.get('user_id')

    conn = get_db_connection()
    cursor = conn.cursor()

    if action == 'approve':
        date = request.form.get('appointment_date')
        cursor.execute("""
            UPDATE APPOINTMENTS
            SET STATUS = 'Approved', EMPLOYEE_ID = %s, APPOINTMENT_DATE = %s
            WHERE APPOINTMENT_ID = %s
        """, (employee_id, date, appointment_id))
        flash("Appointment approved", "success")

    elif action == 'reject':
        reason = request.form.get('reason') or 'No reason given'
        cursor.execute("""
            UPDATE APPOINTMENTS
            SET STATUS = 'Rejected', EMPLOYEE_ID = %s, REJECTION_REASON = %s
            WHERE APPOINTMENT_ID = %s
        """, (employee_id, reason, appointment_id))
        flash("Appointment rejected", "danger")

    conn.commit()
    cursor.close()
    conn.close()
    return redirect(url_for('view_appointments'))


from flask import request, render_template

@app.route('/public_medicines')
def public_medicines():
    category = request.args.get('category', default=None, type=str)
    search = request.args.get('search', default=None, type=str)

    query = """
        SELECT MEDICINE_ID, NAME, MANUFACTURER, EXPIRY_DATE, STOCK, PRICE, CATEGORY, BRAND 
        FROM MEDICINES
        WHERE STOCK > 0
    """
    params = []

    if category:
        query += " AND CATEGORY = %s"
        params.append(category)

    if search:
        query += " AND (NAME LIKE %s OR MANUFACTURER LIKE %s)"
        params.extend([f"%{search}%", f"%{search}%"])

    query += " ORDER BY NAME LIMIT 50"

    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute(query, tuple(params))
    medicines = cursor.fetchall()
    cursor.close()
    conn.close()

    return render_template('public_medicines.html',
                           medicines=medicines,
                           category=category)

@app.route('/public_doctors')
def public_doctors():
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    cursor.execute("SELECT NAME, SPECIALTY, PHONE FROM DOCTORS")
    doctors = cursor.fetchall()

    cursor.close()
    conn.close()
    return render_template('public_doctors.html', doctors=doctors)

@app.route('/public_supplements')
def public_supplements():
    category = request.args.get('category', default='Supplement', type=str)

    query = """
        SELECT MEDICINE_ID, NAME, MANUFACTURER, EXPIRY_DATE, STOCK, PRICE, CATEGORY, BRAND 
        FROM MEDICINES
        WHERE CATEGORY = %s
        ORDER BY NAME LIMIT 50
    """
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute(query, (category,))
    supplements = cursor.fetchall()
    cursor.close()
    conn.close()

    return render_template('public_supplements.html', supplements=supplements, category=category)

#doctor window:

@app.route('/dashboard_doctor')
def dashboard_doctor():
    if 'user_id' not in session or session.get('role') != 'doctor':
        return redirect(url_for('login'))

    doctor_id = session['user_id']
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    cursor.execute("SELECT * FROM DOCTORS WHERE DOCTOR_ID = %s", (doctor_id,))
    doctor = cursor.fetchone()

    cursor.execute("SELECT COUNT(*) AS total_appointments FROM APPOINTMENTS WHERE DOCTOR_ID = %s AND STATUS = 'Approved'", (doctor_id,))
    appointments = cursor.fetchone()

    cursor.execute("SELECT COUNT(*) AS total_prescriptions FROM PRESCRIPTIONS WHERE DOCTOR_ID = %s", (doctor_id,))
    prescriptions = cursor.fetchone()

    cursor.close()
    conn.close()

    stats = {
        'total_appointments': appointments['total_appointments'],
        'total_prescriptions': prescriptions['total_prescriptions']
    }

    return render_template('dashboard_doctor.html', doctor=doctor, stats=stats)



@app.route('/doctor/availability', methods=['GET', 'POST'])
def doctor_availability():
    if 'user_id' not in session or session.get('role') != 'doctor':
        return redirect(url_for('login'))

    doctor_id = session['user_id']
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    if request.method == 'POST':
        start_time = request.form['start_time']
        end_time = request.form['end_time']
        max_patients = request.form['max_patients']

        cursor.execute("""
    UPDATE DOCTORS
    SET AVAILABLE_FROM=%s, 
        AVAILABLE_TO=%s, 
        MAX_PATIENTS_PER_DAY=%s  
    WHERE DOCTOR_ID=%s
""", (start_time, end_time, max_patients, doctor_id))
        conn.commit()
        flash("Availability updated successfully", "success")
        return redirect(url_for('dashboard_doctor'))

    cursor.execute("SELECT * FROM DOCTORS WHERE DOCTOR_ID = %s", (doctor_id,))
    doctor = cursor.fetchone()
    return render_template('doctor_availability.html', doctor=doctor)


@app.route('/appointment_doctor')
def appointment_doctor():
    if 'user_id' not in session or session.get('role') != 'doctor':
        return redirect(url_for('login'))

    doctor_id = session['user_id']
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    cursor.execute("""
        SELECT A.APPOINTMENT_ID, C.NAME AS CUSTOMER_NAME, A.APPOINTMENT_DATE, A.NOTES
        FROM APPOINTMENTS A
        JOIN CUSTOMERS C ON A.CUSTOMER_ID = C.CUSTOMER_ID
        WHERE A.DOCTOR_ID = %s AND A.STATUS = 'Approved'
        ORDER BY A.APPOINTMENT_DATE DESC
    """, (doctor_id,))

    appointments = cursor.fetchall()
    conn.close()

    return render_template('appointment_doctor.html', appointments=appointments)


@app.route('/prescribe_medicine', methods=['GET', 'POST'])
def prescribe_medicine():
    if 'user_id' not in session or session.get('role') != 'doctor':
        return redirect(url_for('login'))

    doctor_id = session['user_id']
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    try:

        cursor.execute("""
            SELECT A.APPOINTMENT_ID, C.CUSTOMER_ID, C.NAME AS CUSTOMER_NAME
            FROM APPOINTMENTS A
            JOIN CUSTOMERS C ON A.CUSTOMER_ID = C.CUSTOMER_ID
            WHERE A.DOCTOR_ID = %s AND A.STATUS = 'Approved'
        """, (doctor_id,))
        appointments = cursor.fetchall()


        cursor.execute("SELECT MEDICINE_ID, NAME FROM MEDICINES WHERE STOCK > 0")
        medicines = cursor.fetchall()

        if request.method == 'POST':
            customer_id = request.form['customer_id']
            medicine_id = request.form['medicine_id']
            quantity = int(request.form['quantity'])
            notes = request.form['notes']


            cursor.execute("""
                INSERT INTO PRESCRIPTIONS 
                (CUSTOMER_ID, DOCTOR_ID, MEDICINE_ID, QUANTITY, NOTES, DATE_ISSUED, STATUS)
                VALUES (%s, %s, %s, %s, %s, CURDATE(), 'PENDING')
            """, (customer_id, doctor_id, medicine_id, quantity, notes))

            conn.commit()
            flash("Prescription created successfully!", "success")
            return redirect(url_for('dashboard_doctor'))

        return render_template('prescribe_medicine.html',
                               appointments=appointments,
                               medicines=medicines)

    except Exception as e:
        conn.rollback()
        flash(f"Error creating prescription: {str(e)}", "danger")
        return redirect(url_for('prescribe_medicine'))
    finally:
        cursor.close()
        conn.close()




#new logics

@app.route('/search')
def search():
    search_query = request.args.get('q', '').strip()

    if not search_query:
        return redirect(url_for('home'))

    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    try:

        cursor.execute("""
            SELECT MEDICINE_ID, NAME, MANUFACTURER, PRICE, STOCK, CATEGORY 
            FROM MEDICINES 
            WHERE NAME LIKE %s OR MANUFACTURER LIKE %s OR CATEGORY LIKE %s
            LIMIT 50
        """, (f"%{search_query}%", f"%{search_query}%", f"%{search_query}%"))

        results = cursor.fetchall()

        # Search doctors
        cursor.execute("""
            SELECT DOCTOR_ID, NAME, SPECIALTY 
            FROM DOCTORS 
            WHERE NAME LIKE %s OR SPECIALTY LIKE %s
            LIMIT 10
        """, (f"%{search_query}%", f"%{search_query}%"))

        doctors = cursor.fetchall()

        return render_template('search_results.html',
                               results=results,
                               doctors=doctors,
                               search_query=search_query)

    except Exception as e:
        flash(f"Search error: {str(e)}", "danger")
        return redirect(url_for('home'))
    finally:
        cursor.close()
        conn.close()





# Cart routes
@app.route('/add_to_cart/<int:product_id>')
def add_to_cart(product_id):
    if 'cart' not in session:
        session['cart'] = {}

    cart = session['cart']
    cart[str(product_id)] = cart.get(str(product_id), 0) + 1
    session['cart'] = cart

    flash("Item added to cart", "success")
    return redirect(request.referrer or url_for('home'))

@app.route('/remove_from_cart/<int:product_id>')
def remove_from_cart(product_id):
    if 'cart' in session:
        cart = session['cart']
        if str(product_id) in cart:
            del cart[str(product_id)]
            session['cart'] = cart
            flash("Item removed from cart", "success")
    return redirect(url_for('view_cart'))

@app.route('/update_cart/<int:product_id>', methods=['POST'])
def update_cart(product_id):
    quantity = request.form.get('quantity', type=int)
    if quantity and quantity > 0:
        if 'cart' in session:
            cart = session['cart']
            cart[str(product_id)] = quantity
            session['cart'] = cart
    return redirect(url_for('view_cart'))

@app.route('/cart')
def view_cart():
    if 'cart' not in session or not session['cart']:
        return render_template('cart.html', items=[], total=0)

    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    try:
        product_ids = list(session['cart'].keys())
        if not product_ids:
            return render_template('cart.html', items=[], total=0)

        format_strings = ','.join(['%s'] * len(product_ids))
        cursor.execute(f"""
            SELECT MEDICINE_ID, NAME, PRICE, STOCK 
            FROM MEDICINES 
            WHERE MEDICINE_ID IN ({format_strings})
        """, tuple(product_ids))

        products = cursor.fetchall()

        items = []
        total = 0

        for product in products:
            quantity = session['cart'][str(product['MEDICINE_ID'])]
            if quantity > product['STOCK']:
                quantity = product['STOCK']
                session['cart'][str(product['MEDICINE_ID'])] = quantity

            subtotal = quantity * product['PRICE']
            total += subtotal

            items.append({
                'id': product['MEDICINE_ID'],
                'name': product['NAME'],
                'price': product['PRICE'],
                'quantity': quantity,
                'subtotal': subtotal,
                'stock': product['STOCK']
            })

        session.modified = True
        return render_template('cart.html', items=items, total=total)

    except Exception as e:
        flash(f"Error loading cart: {str(e)}", "danger")
        return redirect(url_for('home'))
    finally:
        cursor.close()
        conn.close()




@app.route('/checkout')
def checkout():
    if 'user_id' not in session or session.get('role') != 'customer':
        flash("Please login as a customer to checkout", "warning")
        return redirect(url_for('login'))

    if 'cart' not in session or not session['cart']:
        flash("Your cart is empty", "warning")
        return redirect(url_for('home'))

    return render_template('checkout.html')




@app.route('/place_order', methods=['POST'])
def place_order():
    if 'user_id' not in session or session.get('role') != 'customer':
        flash("Unauthorized", "danger")
        return redirect(url_for('login'))

    if 'cart' not in session or not session['cart']:
        flash("Your cart is empty", "danger")
        return redirect(url_for('home'))

    customer_id = session['user_id']
    cart = session['cart']

    conn = get_db_connection()
    cursor = conn.cursor()

    try:

        total = 0
        product_ids = list(cart.keys())
        format_strings = ','.join(['%s'] * len(product_ids))
        cursor.execute(f"""
            SELECT MEDICINE_ID, PRICE FROM MEDICINES 
            WHERE MEDICINE_ID IN ({format_strings})
        """, tuple(product_ids))

        products = cursor.fetchall()
        price_map = {str(p[0]): p[1] for p in products}

        for product_id, quantity in cart.items():
            total += price_map[product_id] * quantity


        cursor.execute("""
            INSERT INTO SALES (CUSTOMER_ID, TOTAL_AMOUNT, SALE_DATE)
            VALUES (%s, %s, NOW())
        """, (customer_id, total))
        sale_id = cursor.lastrowid


        for product_id, quantity in cart.items():
            cursor.execute("""
                INSERT INTO SALE_ITEMS (SALE_ID, MEDICINE_ID, QUANTITY, PRICE)
                VALUES (%s, %s, %s, %s)
            """, (sale_id, product_id, quantity, price_map[product_id]))


            cursor.execute("""
                UPDATE MEDICINES SET STOCK = STOCK - %s
                WHERE MEDICINE_ID = %s
            """, (quantity, product_id))

        conn.commit()
        session.pop('cart', None)
        flash("Order placed successfully!", "success")
        return redirect(url_for('invoice', sale_id=sale_id))

    except Exception as e:
        conn.rollback()
        flash(f"Error placing order: {str(e)}", "danger")
        return redirect(url_for('view_cart'))
    finally:
        cursor.close()
        conn.close()





from werkzeug.utils import secure_filename
import os


UPLOAD_FOLDER = 'static/uploads/prescriptions'
ALLOWED_EXTENSIONS = {'pdf', 'png', 'jpg', 'jpeg'}
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER

def allowed_file(filename):
    return '.' in filename and \
        filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS




@app.route('/upload_prescription', methods=['GET', 'POST'])
def upload_prescription():
    if request.method == 'POST':

        if 'prescription' not in request.files:
            flash('No file selected', 'danger')
            return redirect(request.url)

        file = request.files['prescription']


        if file.filename == '':
            flash('No file selected', 'danger')
            return redirect(request.url)

        if file and allowed_file(file.filename):
            filename = secure_filename(file.filename)


            os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)


            filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
            file.save(filepath)


            if 'user_id' in session and session['role'] == 'customer':
                customer_id = session['user_id']
                conn = get_db_connection()
                cursor = conn.cursor()
                try:
                    cursor.execute("""
                        INSERT INTO PRESCRIPTIONS (CUSTOMER_ID, FILE_PATH, DATE_ISSUED, STATUS)
                        VALUES (%s, %s, NOW(), 'PENDING')
                    """, (customer_id, filepath))
                    conn.commit()
                    flash('Prescription uploaded successfully! Our team will review it shortly.', 'success')
                except Exception as e:
                    conn.rollback()
                    flash(f'Error saving prescription: {str(e)}', 'danger')
                finally:
                    cursor.close()
                    conn.close()
            else:
                flash('Prescription uploaded! Please login to track its status.', 'info')

            return redirect(url_for('home'))

    return render_template('upload_prescription.html')















if __name__ == '__main__':
    app.run(debug=True)
