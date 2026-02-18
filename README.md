# EduSphere School Management System

A comprehensive, production-grade school management system built with Python/Flask.

## 🚀 Quick Start

```bash
# Clone / extract the project
cd sms

# Install dependencies
pip install -r requirements.txt

# Configure environment
cp .env.example .env
# Edit .env with your settings

# Run development server
python run.py
```

Visit `http://localhost:5000` — Login with `admin` / `admin123`

## 📁 Project Structure

```
sms/
├── app/
│   ├── __init__.py          # App factory
│   ├── database.py          # DB init, models, seeding
│   ├── auth_utils.py        # Auth decorators, password hashing
│   ├── views/               # Blueprint route handlers
│   │   ├── auth.py          # Login/logout
│   │   ├── dashboard.py     # Main dashboard
│   │   ├── students.py      # Student management
│   │   ├── fees.py          # Fee & finance management
│   │   ├── exams.py         # Exams & results
│   │   ├── attendance.py    # Attendance tracking
│   │   ├── staff.py         # Staff management
│   │   ├── cbc.py           # CBC curriculum
│   │   ├── timetable.py     # Timetable scheduling
│   │   ├── comms.py         # Communications/SMS
│   │   ├── inventory.py     # Inventory management
│   │   ├── library.py       # Library management
│   │   ├── discipline.py    # Discipline tracking
│   │   ├── parent.py        # Parent portal
│   │   ├── analytics.py     # Analytics & charts
│   │   ├── admin.py         # System administration
│   │   └── reports.py       # Report generation
│   ├── static/
│   │   ├── css/main.css     # Design system stylesheet
│   │   └── js/main.js       # Application JavaScript
│   └── templates/           # Jinja2 HTML templates
├── run.py                   # Entry point
├── requirements.txt         # Python dependencies
└── README.md
```

## 🔧 Environment Variables (.env)

```ini
SECRET_KEY=your-super-secret-key-here
DATABASE_URL=mysql+pymysql://user:pass@localhost/sms_db
REDIS_URL=redis://localhost:6379/0

# M-Pesa
MPESA_CONSUMER_KEY=your_consumer_key
MPESA_CONSUMER_SECRET=your_consumer_secret
MPESA_SHORTCODE=174379
MPESA_PASSKEY=your_passkey
MPESA_CALLBACK_URL=https://yourschool.ac.ke/fees/mpesa/callback
MPESA_ENVIRONMENT=sandbox  # or 'production'

# SMS (Africa's Talking)
SMS_API_KEY=your_africastalking_key
SMS_USERNAME=sandbox
SMS_SENDER_ID=SCHOOL

# Email
MAIL_SERVER=smtp.gmail.com
MAIL_PORT=587
MAIL_USERNAME=school@gmail.com
MAIL_PASSWORD=app_password
MAIL_DEFAULT_SENDER=school@gmail.com
```

## 🏭 Production Deployment (Ubuntu VPS)

```bash
# 1. Install system dependencies
sudo apt update && sudo apt install -y nginx python3-pip mysql-server redis-server

# 2. Setup MySQL database
mysql -u root -p
CREATE DATABASE sms_db CHARACTER SET utf8mb4;
CREATE USER 'smsuser'@'localhost' IDENTIFIED BY 'StrongPassword123';
GRANT ALL ON sms_db.* TO 'smsuser'@'localhost';

# 3. Install Python deps
pip3 install -r requirements.txt

# 4. Configure .env for production
DATABASE_URL=mysql+pymysql://smsuser:StrongPassword123@localhost/sms_db

# 5. Create systemd service
sudo nano /etc/systemd/system/edusphere.service
# (see service file below)

# 6. Configure Nginx
sudo nano /etc/nginx/sites-available/edusphere
# (see nginx config below)

# 7. SSL with Let's Encrypt
sudo certbot --nginx -d school.ac.ke
```

### Systemd Service

```ini
[Unit]
Description=EduSphere SMS
After=network.target mysql.service

[Service]
User=www-data
WorkingDirectory=/var/www/sms
ExecStart=/usr/local/bin/gunicorn -w 4 -b 127.0.0.1:5000 "app:create_app()"
Restart=always

[Install]
WantedBy=multi-user.target
```

### Nginx Config

```nginx
server {
    server_name school.ac.ke;
    location / {
        proxy_pass http://127.0.0.1:5000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
    }
    location /static/ {
        alias /var/www/sms/app/static/;
    }
}
```

## 👥 Default User Accounts

| Username | Password   | Role         |
|----------|-----------|--------------|
| admin    | admin123  | Master Admin |

## 🔑 User Roles

- **master_admin** — Full system access
- **admin** — School administration
- **teacher** — Attendance, marks, CBC, timetable
- **bursar** — Fees, payments, finance
- **parent** — View child's data (read-only)
- **librarian** — Library module only

## 📱 M-Pesa Integration

The system integrates with Safaricom Daraja API v2 for STK Push payments.
See `app/views/fees.py` → `mpesa_stkpush()` for the integration point.

Register at: https://developer.safaricom.co.ke

## 🌐 Key URLs

- `/` — Dashboard
- `/students` — Student management
- `/fees` — Fee collection & finance
- `/exams` — Exams & marks entry
- `/attendance` — Daily register
- `/cbc` — CBC assessment
- `/timetable` — Class scheduling
- `/analytics` — Charts & insights
- `/reports` — Printable reports
- `/admin` — System administration
- `/parent` — Parent portal

## 📄 License

Proprietary — EduSphere School Management System © 2025
