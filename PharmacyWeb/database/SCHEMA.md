# Pharmacy database schema

Database: `Pharmacy` (MySQL 8.0+, InnoDB, utf8mb4)

| Table | Purpose | Main relationships |
|---|---|---|
| `ADMIN` | Admin login | Standalone |
| `CUSTOMERS` | Customer accounts and contact details | Referenced by sales, appointments and prescriptions |
| `EMPLOYEES` | Employee accounts and roles | Referenced by sales, purchases, appointments and inventory logs |
| `DOCTORS` | Doctor profiles and login/availability fields | Referenced by appointments and prescriptions |
| `SUPPLIERS` | Supplier contact details | Referenced by purchases |
| `MEDICINES` | Medicine catalogue, price, stock and expiry | Referenced by sale items, purchases, prescriptions and inventory logs |
| `SALES` | Sale header and total | References customer and employee |
| `SALE_ITEMS` | Individual medicines in a sale | References sales and medicines |
| `PURCHASES` | Stock purchase history | References supplier, medicine and employee |
| `APPOINTMENTS` | Customer requests and approval/rejection | References customer, doctor and employee |
| `PRESCRIPTIONS` | Uploaded and doctor-created prescriptions | References customer, doctor, medicine and optionally a sale |
| `INVENTORY_LOGS` | Stock movement audit entries | References medicine and employee |

## Important implementation notes

- The schema includes both prescription workflows present in `app.py`: uploaded files (`FILE_PATH`) and doctor-created medicine prescriptions (`MEDICINE_ID`, `QUANTITY`, `DOCTOR_ID`).
- `DOCTORS.USERNAME` and `DOCTORS.PASSWORD` are included because the login route queries those columns.
- The application currently stores and compares passwords as plain text. The demo accounts are only for local testing. Before production use, update registration/login and account creation to use Werkzeug password hashing (`generate_password_hash` / `check_password_hash`).
- The application uses a session-based cart; there is no cart table referenced by the current Python code.
- This schema is based on the SQL queries and inserts in the supplied `app.py`. If you change application features, update the schema accordingly.
