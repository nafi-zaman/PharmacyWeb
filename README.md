# Pharmacy Management System (PharmacyWeb)

A web-based Pharmacy Management System built using **Python, Flask, MySQL, HTML, CSS, and JavaScript**. This project was developed to manage different pharmacy operations through a single web application.

The system includes separate dashboards for Admin, Employees, Doctors, and Customers, with features for medicine inventory, sales, purchases, prescriptions, and appointment management.

**Project Status:** Ongoing improvements and development.

## Features

### 1. Admin Dashboard
- View pharmacy statistics and reports.
- Manage employees and customers.
- Manage doctors.
- Monitor pharmacy operations.

### 2. Employee Dashboard
- Manage medicine inventory.
- Add, edit, and delete medicines.
- Handle medicine sales.
- Manage purchases and suppliers.
- View sales records and invoices.
- Handle customer appointments.

### 3. Doctor Dashboard
- View appointment requests.
- Manage availability.
- Prescribe medicines to patients.

### 4. Customer Dashboard
- Create a customer account and log in.
- Browse available medicines.
- Search for medicines.
- Add medicines to a shopping cart.
- Place medicine orders.
- Upload prescriptions.
- Request doctor appointments.

### 5. Inventory Management
- Store medicine information.
- Track medicine prices and stock quantities.
- Manage medicine expiry dates.
- Maintain purchase records.

### 6. Sales and Reports
- Record medicine sales.
- Generate invoices.
- View sales and purchase information.
- Display pharmacy reports.

## Technologies Used

| Technology | Purpose |
|---|---|
| Python | Main programming language |
| Flask | Backend web framework |
| MySQL | Database management |
| HTML | Web page structure |
| CSS | Styling and layout |
| JavaScript | Frontend interactions |
| Jinja2 | Dynamic HTML templates |

## Project Structure

```text
PharmacyWeb/
│
├── app.py
│
├── database/
│   ├── pharmacy.sql
│   └── SCHEMA.md
│
├── db_utils/
│   └── db_connect.py
│
├── static/
│   ├── styles.css
│   └── images/
│
├── templates/
│   ├── home.html
│   ├── login.html
│   ├── register.html
│   ├── dashboard_admin.html
│   ├── dashboard_employee.html
│   ├── dashboard_customer.html
│   ├── dashboard_doctor.html
│   └── ...
│
├── requirements.txt
├── .env.example
└── README.md
```

## Installation and Setup

Follow these steps to run the project locally.

### Prerequisites

- Python 3.10 or newer
- MySQL Server 8.0 or newer
- MySQL Workbench (recommended)
- Git (optional)

### Step 1: Clone the repository

```bash
git clone https://github.com/nafi-zaman/PharmacyWeb.git
```

Move into the project directory:

```bash
cd PharmacyWeb
```

### Step 2: Create a virtual environment

```bash
python -m venv .venv
```

Activate it on Windows:

```bash
.venv\Scripts\activate
```

For macOS/Linux:

```bash
source .venv/bin/activate
```

### Step 3: Install dependencies

```bash
pip install -r requirements.txt
pip install python-dotenv
```

### Step 4: Set up the database

1. Open MySQL Workbench.
2. Connect to your MySQL server.
3. Open the `database/pharmacy.sql` file.
4. Execute the SQL script.

This will create the `Pharmacy` database, its tables, relationships, and sample data.

**Note:** The SQL script drops and recreates existing tables. Do not run it against a database containing data you want to keep.

### Step 5: Configure environment variables

Create a copy of `.env.example` and name it `.env`.

Update the database settings according to your local MySQL configuration:

```env
DB_HOST=localhost
DB_PORT=3306
DB_USER=root
DB_PASSWORD=your_mysql_password
DB_NAME=Pharmacy
FLASK_SECRET_KEY=your_secret_key
```

### Step 6: Run the application

```bash
python app.py
```

Open your browser and visit:

```text
http://127.0.0.1:5000/
```

## Database

The project uses MySQL as its database.

The database includes tables for:

- Admin
- Customers
- Employees
- Doctors
- Medicines
- Suppliers
- Sales
- Sale Items
- Purchases
- Appointments
- Prescriptions
- Inventory Logs

For more database information, see [Database Schema](database/SCHEMA.md).

For additional setup instructions, see [README_DATABASE.md](README_DATABASE.md).

## Current Development

This project is being maintained and improved.

Some features and workflows are still being refined. Future updates will focus on:

- Improving existing application functionality.
- Completing inventory activity tracking.
- Improving prescription and appointment management.
- Improving the checkout and ordering process.
- Adding automated tests.
- Improving project structure and documentation.

## Future Improvements

- Better appointment scheduling and availability management.
- Improved inventory tracking and reporting.
- More complete order management.
- Automated testing using Pytest.
- Improved user interface and responsiveness.
- Application deployment.

## Author

**Nafi Zaman**

GitHub: [nafi-zaman](https://github.com/nafi-zaman)

---

*This project was developed as a practical project to learn and apply web development, backend programming, database management, and application development using Python and Flask.*
