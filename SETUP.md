# Quick Setup Guide

## Step-by-Step Installation

### 1. Install Python Dependencies
```bash
pip install -r requirements.txt
```

### 2. Install Node.js Dependencies
```bash
cd frontend
npm install
cd ..
```

### 3. Initialize Database
```bash
python manage.py migrate
```

### 4. (Optional) Create Django Admin User
```bash
python manage.py createsuperuser
```

### 5. Run the Application

**Option A: Single Command**
```bash
python app.py
```

**Option B: Separate Terminals**

Terminal 1 (Backend):
```bash
python manage.py runserver
```

Terminal 2 (Frontend):
```bash
cd frontend
npm start
```

### 6. Access the Application
- Frontend: http://localhost:3000
- Backend API: http://localhost:8000
- Admin Panel: http://localhost:8000/admin

## First Run Notes

1. **Data Ingestion**: The app automatically starts ingesting data from Binance when Django starts. Wait 10-30 seconds for initial data.

2. **Default Symbols**: BTCUSDT, ETHUSDT, BNBUSDT are streamed by default.

3. **Real-Time Updates**: The frontend polls the API every 2 seconds for updates.

4. **Alerts**: Alerts are evaluated every 5 seconds automatically.

## Troubleshooting

- **Port 8000 or 3000 already in use**: Change ports in `manage.py runserver 8001` and `frontend/package.json` proxy setting
- **npm install fails**: Try `npm install --legacy-peer-deps`
- **Django migration errors**: Delete `db.sqlite3` and run `python manage.py migrate` again
- **No data**: Check internet connection and wait longer for Binance WebSocket to connect



