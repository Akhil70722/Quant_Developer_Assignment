# Quick Setup Guide

## No Environment Variables Needed!

This project works **without any environment variables**. All defaults are configured.

## Starting the Application

### Option 1: Use the Launcher (Recommended)

From the project root directory:

```bash
python app.py
```

This will:
1. Start the Django backend on http://localhost:8000
2. Start the React frontend on http://localhost:3000
3. Automatically start data ingestion from Binance

### Option 2: Manual Start

**Terminal 1 - Backend:**
```bash
cd backend
python manage.py runserver
```

**Terminal 2 - Frontend:**
```bash
cd frontend
npm run dev
```

## Troubleshooting

### Proxy Errors (Safe to Ignore - NOT A REAL ERROR!)
If you see proxy errors like:
```
Proxy error: Could not proxy request /main.xxx.hot-update.json
Proxy error: Could not proxy request /favicon.ico
```

**These are COMPLETELY NORMAL and SAFE TO IGNORE!** 

**What's happening:**
- React's webpack dev server tries to proxy ALL requests to the backend
- But webpack hot-reload files (`.hot-update.json`) and `favicon.ico` don't exist on the backend
- These proxy errors are just warnings - they don't break anything
- Your actual API calls (`/api/*`) work perfectly fine via CORS

**The app is working correctly!** You can safely ignore these messages.

### Backend Not Running
If you see "Cannot connect to backend API" errors:

1. **Verify backend is running:**
   ```bash
   cd backend
   python manage.py runserver
   ```
   You should see: `Starting development server at http://127.0.0.1:8000/`

2. **Test backend connection:**
   ```bash
   python test_backend.py
   ```
   This will verify the backend is accessible.

3. **Check the URL:**
   - Backend should be on: `http://localhost:8000` or `http://127.0.0.1:8000`
   - Frontend expects: `http://localhost:8000` (see `frontend/src/config.js`)

4. **Wait a few seconds** after starting - ingestion takes 2-3 seconds to initialize

### Node.js Memory Error (RangeError: Array buffer allocation failed)
If you see memory allocation errors:
1. **Clear webpack cache:**
   ```bash
   cd frontend
   # Windows PowerShell:
   Remove-Item -Recurse -Force node_modules\.cache
   # Or manually delete: frontend/node_modules/.cache folder
   ```

2. **Restart the frontend:**
   ```bash
   npm run dev
   ```

3. The memory limit has been increased to 8GB. If errors persist, try:
   - Close other applications to free up system memory
   - Restart your computer if memory is very low

### No Data Showing
1. Wait 10-30 seconds after starting - Binance WebSocket needs time to connect and start receiving data
2. Check browser console for any errors
3. Verify backend is running and receiving data:
   ```bash
   cd backend
   python manage.py shell
   ```
   Then in the shell:
   ```python
   from core.models import Tick
   print(f"Total ticks: {Tick.objects.count()}")
   ```

### Port Already in Use
If port 3000 or 8000 is already in use:
- **Frontend (3000)**: Kill the process using port 3000 or change the port in `frontend/package.json`
- **Backend (8000)**: Kill the process using port 8000 or run Django on a different port:
  ```bash
  python manage.py runserver 8001
  ```
  Then update `frontend/src/config.js` to use `http://localhost:8001`

## What to Expect

1. **First Start**: 
   - Frontend compiles (may take 1-2 minutes)
   - Backend starts Django server
   - Ingestion auto-starts after 2 seconds
   - Data appears after 10-30 seconds

2. **Normal Operation**:
   - WebSocket connects to Binance
   - Ticks are saved to database
   - Frontend polls for updates every 5 seconds
   - Charts update automatically

3. **Common Messages** (Normal):
   - "WebSocket keepalive timeout" - Normal, connection auto-reconnects
   - "No data available yet" - Wait a bit longer for data to arrive
   - Proxy errors for hot-update.json - Safe to ignore

## API Endpoints

All API endpoints are under `/api/`:
- `POST /api/ingestion/start/` - Start data ingestion
- `GET /api/analytics/symbol/<symbol>/stats/` - Get symbol statistics
- `GET /api/analytics/pair/` - Get pair analytics
- `GET /api/alerts/` - List alerts
- And more...

See `backend/core/urls.py` for the complete list.

