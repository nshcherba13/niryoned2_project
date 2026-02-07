# Robotics Web Interface — Project Setup (Local)

This guide describes step by step how each of us can run the project locally.

---

## 1. Create the `.env` file

```bash
cd web_interface
cp env.example .env
```

In the `.env` file please make sure to configure the email credentials properly.

You **must fill in** the following variables:

- `MAIL_USERNAME`
- `MAIL_PASSWORD`

These credentials are required because the system sends **email notifications** in the following cases:

- when a **new admin user** is created
- when an **existing admin user** is deleted

The email account should be a valid mailbox (e.g. a dedicated project Gmail account).
For Gmail, an **App Password** is required instead of the regular account password.

⚠️ **Important:**  
Without valid email credentials, admin-related notifications will not be sent and related features may fail silently.


---

## 2. Start the PostgreSQL container

From the `web_interface` directory:

```bash
docker-compose up -d
```

This will automatically create:

- the container `robot_postgres`
- the database `robotdb`
- a persistent Docker volume

Optional: check the logs

```bash
docker logs robot_postgres
```

Make sure you see a message like:

```
database system is ready to accept connections
```

---

## 3. Set up a Python virtual environment

A local development environment is recommended:

```bash
cd web_interface
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

---

## 4. Create DB tables + default Admin user (recommended)

After the PostgreSQL container is running, execute the initialization scripts.  
These scripts:

- create a default admin user and a default robot (only if it does not exist yet)

Run:

```bash
python -m app.scripts.create_default_admin
```

Default login:

- **Email:** `admin@admin.com`  
- **Password:** `password`

---

## 5. Create a default Robot entry (recommended)

The system expects at least one robot entry in the `robots` table (for IP, poses, sorting, etc.).  
We **strongly recommend** running the robot initialization script as well.

Run:

```bash
python -m app.scripts.create_default_robot
```

Expected output (example):

- First run →  
  `Default robot created: Robot 1 (Niryo) / 169.254.200.200`
- Later runs →  
  `Default robot already exists.`

> If you use a different robot IP address, update it either in the script or later in the UI settings.

---

## 6. Start the Flask application

Run the app via `run.py`:

```bash
python run.py
```

---

### Notes

- We **highly recommend** running both scripts:
  - `create_default_admin`
  - `create_default_robot`
