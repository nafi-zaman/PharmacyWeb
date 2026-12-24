# MySQL setup for PharmacyWeb

## Requirements

- MySQL Server 8.0 or newer
- Python 3.10+ (the supplied virtual environment was not included)
- The Python packages in `requirements.txt`

## 1. Create the database and demo data

From the project root, open MySQL Workbench and run `database/pharmacy.sql`, or use a terminal:

```bash
mysql -u root -p < database/pharmacy.sql
```

Enter your MySQL root password when prompted. The script creates the `Pharmacy` database, all tables, indexes, foreign keys and demo records.

**Important:** The SQL script drops and recreates the tables each time it runs. Do not run it against a database containing data you want to keep.

## 2. Configure the connection

Copy `.env.example` to `.env` and set the values for your local MySQL installation:

```env
DB_HOST=localhost
DB_PORT=3306
DB_USER=root
DB_PASSWORD=your_mysql_password
DB_NAME=Pharmacy
FLASK_SECRET_KEY=replace-this-with-a-long-random-secret
```

If you use a dedicated MySQL user, create it in MySQL and grant it access to the `Pharmacy` database. For example, run these statements as a MySQL administrator (replace the password):

```sql
CREATE USER 'pharmacy_user'@'localhost' IDENTIFIED BY 'choose_a_strong_password';
GRANT SELECT, INSERT, UPDATE, DELETE, CREATE, ALTER, INDEX, REFERENCES
ON Pharmacy.* TO 'pharmacy_user'@'localhost';
FLUSH PRIVILEGES;
```

Then set `DB_USER=pharmacy_user` and `DB_PASSWORD=choose_a_strong_password` in `.env`.

## 3. Install Python dependencies

```bash
python -m venv .venv
```

Windows:

```bat
.venv\\Scripts\\activate
```

macOS/Linux:

```bash
source .venv/bin/activate
```

Install packages:

```bash
pip install -r requirements.txt
pip install python-dotenv
```

`db_utils/db_connect.py` loads the `.env` file using `python-dotenv`. If you prefer not to use `.env`, set the database environment variables in your operating system before launching the app.

In `app.py`, replace the current hard-coded secret-key line:

```python
app.secret_key = 'your_secret_key_here'
```

with:

```python
import os
from dotenv import load_dotenv

load_dotenv()
app.secret_key = os.getenv("FLASK_SECRET_KEY", "development-only-change-me")
```

Place the imports with the other imports at the top of `app.py`. The fallback key is for local development only.

## 4. Run the application

From the directory containing `app.py`:

```bash
python app.py
```

Open `http://127.0.0.1:5000/` in your browser.

## 5. Demo login accounts

| Role | Username field | Password |
|---|---|---|
| Admin | `admin` | `admin123` |
| Employee | `Demo Employee` | `employee123` |
| Customer | `Demo Customer` | `customer123` |
| Doctor | `doctor` | `doctor123` |

The employee and customer login route uses the person's **name** as the username. Doctor login uses `DOCTORS.USERNAME`.

These are public demo credentials. Change/remove them before deployment. Do not use this plain-text password implementation for a real pharmacy or production service.

## Troubleshooting

- **Access denied:** check `DB_USER` and `DB_PASSWORD`.
- **Can't connect to MySQL server:** ensure the MySQL service is running and `DB_HOST` / `DB_PORT` are correct.
- **Unknown database `Pharmacy`:** run `database/pharmacy.sql`.
- **Table doesn't exist:** confirm you imported the SQL script into the `Pharmacy` database.
- **Module not found:** activate the virtual environment and run `pip install -r requirements.txt`.
