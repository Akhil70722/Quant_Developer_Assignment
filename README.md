# Quant Developer Assignment - Real-Time Analytics Dashboard

A complete analytical application demonstrating end-to-end capabilities from real-time data ingestion to quantitative analytics and interactive visualization. Built with **Django** (backend) and **React** (frontend).

## Architecture Overview

- **Backend**: Django REST Framework with SQLite database
- **Frontend**: React with Plotly.js for interactive charts
- **Data Source**: Binance WebSocket streams (live tick data)
- **Analytics**: OLS regression, spread calculation, z-score, ADF test, rolling correlation

## Features

### Core Functionality
- ✅ Real-time tick data ingestion from Binance WebSocket
- ✅ Data storage and resampling (tick, 1s, 1min, 5min)
- ✅ Pair analytics: hedge ratio, spread, z-score, ADF test, rolling correlation
- ✅ Interactive charts with zoom, pan, and hover
- ✅ Custom alert system (z-score thresholds)
- ✅ Data export (CSV)
- ✅ Multi-symbol support

### Analytics Implemented
1. **Price Statistics**: Mean, std, min, max, rolling stats
2. **Hedge Ratio**: OLS regression (X on Y)
3. **Spread**: X - β × Y
4. **Z-score**: Normalized spread over rolling window
5. **ADF Test**: Augmented Dickey-Fuller test for stationarity
6. **Rolling Correlation**: Dynamic correlation between pairs

## Project Structure

```
Quant_Developer_Assignment/
├── app.py                 # Main launcher script
├── manage.py              # Django management script
├── requirements.txt       # Python dependencies
├── quant_analytics/       # Django project settings
│   ├── settings.py
│   ├── urls.py
│   └── ...
├── ingestion/             # Django app: WebSocket ingestion
│   ├── models.py          # Tick model
│   ├── tasks.py           # Background ingestion thread
│   └── views.py           # API endpoints
├── analytics/             # Django app: Analytics computation
│   ├── views.py           # Analytics API endpoints
│   └── urls.py
├── alerts/                # Django app: Alert management
│   ├── models.py          # Alert and AlertEvent models
│   ├── views.py           # Alert API endpoints
│   └── serializers.py
└── frontend/              # React application
    ├── package.json
    ├── src/
    │   ├── App.js
    │   ├── components/
    │   │   ├── Dashboard.js
    │   │   ├── PriceChart.js
    │   │   ├── PairAnalytics.js
    │   │   ├── AlertsPanel.js
    │   │   └── Sidebar.js
    │   └── ...
    └── ...
```

## Setup Instructions

### Prerequisites
- Python 3.8+
- Node.js 16+ and npm
- Internet connection (for Binance WebSocket)

### Installation

1. **Clone the repository** (if applicable)
   ```bash
   cd Quant_Developer_Assignment
   ```

2. **Install Python dependencies**
   ```bash
   pip install -r requirements.txt
   ```

3. **Install React dependencies**
   ```bash
   cd frontend
   npm install
   cd ..
   ```

4. **Run Django migrations**
   ```bash
   python manage.py migrate
   ```

### Running the Application

#### Option 1: Single Command (Recommended)
```bash
python app.py
```

This will:
- Run Django migrations
- Start Django backend on `http://localhost:8000`
- Start React frontend on `http://localhost:3000`

#### Option 2: Manual Start

**Terminal 1 - Django Backend:**
```bash
python manage.py runserver
```

**Terminal 2 - React Frontend:**
```bash
cd frontend
npm start
```

### Access the Application

- **Frontend Dashboard**: http://localhost:3000
- **Django API**: http://localhost:8000
- **Django Admin**: http://localhost:8000/admin (create superuser with `python manage.py createsuperuser`)

## API Endpoints

### Ingestion
- `POST /api/ingestion/start/` - Start ingestion for symbols
- `POST /api/ingestion/stop/` - Stop ingestion

### Analytics
- `GET /api/analytics/symbol/<symbol>/stats/` - Get symbol statistics
- `GET /api/analytics/symbol/<symbol>/series/` - Get time series data
- `GET /api/analytics/pair/` - Compute pair analytics
  - Query params: `symbol_x`, `symbol_y`, `timeframe`, `lookback_minutes`, `window`
- `GET /api/analytics/export/` - Export CSV data

### Alerts
- `GET /api/alerts/` - List all alerts
- `POST /api/alerts/` - Create new alert
- `GET /api/alerts/<id>/` - Get alert details
- `PATCH /api/alerts/<id>/` - Update alert
- `DELETE /api/alerts/<id>/` - Delete alert
- `POST /api/alerts/evaluate/` - Evaluate all active alerts
- `GET /api/alerts/events/` - Get recent alert triggers

## Usage Guide

### 1. Starting Data Ingestion
Ingestion starts automatically when the app launches. It connects to Binance WebSocket and streams tick data for default symbols: `BTCUSDT`, `ETHUSDT`, `BNBUSDT`.

### 2. Viewing Analytics
- Select symbols X and Y from the sidebar
- Choose timeframe (tick, 1s, 1min, 5min)
- Adjust lookback window and rolling window size
- View real-time price charts, spread, z-score, and correlation plots

### 3. Creating Alerts
- Set z-score threshold (e.g., 2.0)
- Choose direction (above/below)
- Click "Create Alert"
- Alerts are evaluated every 5 seconds automatically

### 4. Exporting Data
- Click "Download CSV Export" in the Pair Analytics section
- CSV includes: timestamp, price_x, price_y, spread, zscore

## Design Decisions

### Backend Architecture
- **Django**: Chosen for robust ORM, admin interface, and REST framework
- **SQLite**: Lightweight, file-based, sufficient for local development
- **Background Threading**: WebSocket ingestion runs in daemon thread to avoid blocking
- **REST API**: Clean separation between frontend and backend, easy to extend

### Frontend Architecture
- **React**: Component-based, modern UI framework
- **Plotly.js**: Interactive charts with zoom/pan/hover out-of-the-box
- **Polling**: 2-second refresh for real-time updates (can be upgraded to WebSocket)
- **Axios**: HTTP client for API calls

### Extensibility
- **Modular Django Apps**: Each feature (ingestion, analytics, alerts) is a separate app
- **API-First Design**: Frontend can be replaced without backend changes
- **Database Abstraction**: Easy to switch from SQLite to PostgreSQL
- **Analytics Functions**: Isolated in views, easy to add new metrics

## Methodology

### Data Flow
1. **Ingestion**: Binance WebSocket → Django model (Tick) → SQLite
2. **Processing**: Raw ticks → Resampled series (pandas) → Analytics computation
3. **API**: Django views → REST endpoints → JSON responses
4. **Visualization**: React fetches JSON → Plotly.js renders charts

### Analytics Computation
- **Hedge Ratio**: OLS regression on recent window (X = α + βY)
- **Spread**: X - βY (demeaned)
- **Z-score**: (spread - rolling_mean) / rolling_std
- **ADF Test**: Tests for stationarity (null: non-stationary)
- **Rolling Correlation**: Pearson correlation over rolling window

### Real-Time Updates
- **Tick-level data**: Updates every ~500ms-2s (depends on Binance stream)
- **Resampled charts**: Update when new bar is formed (e.g., every 1min for 1min timeframe)
- **Analytics**: Recalculated on each API call (cached in frontend for 2 seconds)

## ChatGPT Usage Transparency

This project was developed with assistance from ChatGPT (Claude/GPT-4) for:

1. **Initial Architecture Planning**: Discussed Django + React structure, API design patterns
2. **Code Generation**: Generated boilerplate for Django models, views, serializers, React components
3. **Debugging**: Resolved issues with WebSocket connection, pandas resampling, Plotly integration
4. **Documentation**: Structured README, code comments, API documentation

**Prompts Used**:
- "Design a Django + React architecture for real-time trading analytics"
- "Create Django REST API endpoints for pair trading analytics"
- "Build React components with Plotly charts for financial data visualization"
- "Implement WebSocket ingestion from Binance in Django background thread"

All code was reviewed, tested, and customized for this specific assignment requirements.

## Future Enhancements

Potential extensions (not implemented, but architecture supports):
- WebSocket push from Django to React (using Django Channels)
- Kalman Filter for dynamic hedge ratio
- Robust regression (Huber, Theil-Sen)
- Mean-reversion backtesting
- Cross-correlation heatmaps
- OHLC data upload functionality
- More sophisticated alert rules

## Troubleshooting

### Django won't start
- Check Python version: `python --version` (need 3.8+)
- Install dependencies: `pip install -r requirements.txt`
- Run migrations: `python manage.py migrate`

### React won't start
- Check Node version: `node --version` (need 16+)
- Install dependencies: `cd frontend && npm install`
- Check for port conflicts (3000, 8000)

### No data showing
- Wait 10-30 seconds for initial data ingestion
- Check Django logs for WebSocket connection errors
- Verify internet connection (Binance WebSocket requires internet)
- Check browser console for API errors

### Charts not updating
- Refresh the page
- Check browser console for errors
- Verify Django API is responding: `curl http://localhost:8000/api/analytics/symbol/BTCUSDT/stats/`

## License

This project is created for evaluation purposes.

## Contact

For questions or issues, please refer to the assignment documentation.



