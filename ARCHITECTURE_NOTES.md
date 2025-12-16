# Architecture Notes

## Technology Stack

### Backend
- **Django 5.0.1**: Web framework with ORM
- **Django REST Framework**: RESTful API endpoints
- **SQLite**: Database (can be swapped for PostgreSQL)
- **WebSockets (websockets library)**: Binance data ingestion
- **Pandas, NumPy, Statsmodels**: Analytics computation

### Frontend
- **React 18.2**: UI framework
- **Plotly.js**: Interactive charts
- **Axios**: HTTP client for API calls

## Architecture Diagram

**Note**: An architecture diagram should be created using draw.io or similar tool showing:
1. Data flow: Binance WebSocket → Django Ingestion → SQLite → Analytics → REST API → React
2. Components: Ingestion app, Analytics app, Alerts app, React components
3. Real-time updates: Polling mechanism (2s for data, 5s for alerts)

The diagram should include:
- External: Binance WebSocket
- Django Layer: Models, Views, URLs, Background Threads
- Database: SQLite (Tick, Alert, AlertEvent tables)
- API Layer: REST endpoints
- Frontend: React components, Plotly charts
- Alert System: Evaluation loop

## Key Design Decisions

### 1. Modular Django Apps
- **ingestion/**: Handles WebSocket connection and data storage
- **analytics/**: Computes all quantitative metrics
- **alerts/**: Manages alert definitions and evaluation

### 2. API-First Design
- Frontend and backend are completely decoupled
- Easy to add mobile app, CLI tool, or different frontend
- RESTful endpoints with JSON responses

### 3. Real-Time Strategy
- **Current**: Polling (2s for data, 5s for alerts)
- **Future**: Can upgrade to WebSocket push using Django Channels
- Background thread for ingestion (non-blocking)

### 4. Database Design
- **Tick model**: Stores raw tick data with indexes on (symbol, ts)
- **Alert model**: Alert definitions with active/inactive state
- **AlertEvent model**: Historical trigger records

### 5. Analytics Computation
- All analytics computed on-demand (no pre-computation)
- Uses pandas for efficient time-series operations
- Rolling windows for z-score and correlation
- OLS regression for hedge ratio

## Extensibility Points

### Adding New Data Source
1. Create new Django app (e.g., `cme_ingestion`)
2. Implement similar model and ingestion task
3. Reuse analytics views (they work with any Tick model)

### Adding New Analytics
1. Add function to `analytics/views.py`
2. Create new API endpoint in `analytics/urls.py`
3. Add React component to fetch and display

### Adding New Alert Types
1. Extend `Alert` model with new fields
2. Update `evaluate_alerts()` in `alerts/views.py`
3. Update React alert creation form

### Scaling Considerations
- **Database**: Switch to PostgreSQL for production
- **Caching**: Add Redis for frequently accessed analytics
- **WebSocket**: Use Django Channels for real-time push
- **Background Tasks**: Use Celery for heavy computations
- **Load Balancing**: Django can be deployed behind nginx/gunicorn

## File Organization

```
quant_analytics/          # Django project settings
├── settings.py           # Main configuration
├── urls.py               # Root URL routing
└── wsgi.py/asgi.py       # WSGI/ASGI entry points

ingestion/                # Data ingestion app
├── models.py             # Tick model
├── tasks.py              # WebSocket ingestion thread
├── views.py              # API endpoints (start/stop)
└── admin.py              # Django admin interface

analytics/                # Analytics computation app
├── views.py               # All analytics endpoints
└── urls.py                # URL routing

alerts/                   # Alert management app
├── models.py              # Alert, AlertEvent models
├── views.py               # CRUD + evaluation endpoints
├── serializers.py         # DRF serializers
└── urls.py                # URL routing

frontend/                  # React application
├── src/
│   ├── App.js             # Main app component
│   ├── components/
│   │   ├── Dashboard.js   # Main dashboard
│   │   ├── PriceChart.js  # Price visualization
│   │   ├── PairAnalytics.js # Pair analytics charts
│   │   ├── AlertsPanel.js # Alert management UI
│   │   └── Sidebar.js     # Configuration sidebar
│   └── config.js          # API base URL
└── package.json           # Node dependencies
```

## API Endpoint Summary

### Ingestion
- `POST /api/ingestion/start/` - Start ingestion
- `POST /api/ingestion/stop/` - Stop ingestion

### Analytics
- `GET /api/analytics/symbol/<symbol>/stats/` - Symbol statistics
- `GET /api/analytics/symbol/<symbol>/series/` - Time series data
- `GET /api/analytics/pair/` - Pair analytics (spread, z-score, etc.)
- `GET /api/analytics/export/` - CSV export

### Alerts
- `GET /api/alerts/` - List alerts
- `POST /api/alerts/` - Create alert
- `GET /api/alerts/<id>/` - Get alert
- `PATCH /api/alerts/<id>/` - Update alert
- `DELETE /api/alerts/<id>/` - Delete alert
- `POST /api/alerts/evaluate/` - Evaluate all alerts
- `GET /api/alerts/events/` - Get trigger events

## Data Flow Example

1. **Ingestion**:
   - Binance WebSocket sends tick: `{symbol: "BTCUSDT", price: 50000, qty: 0.1, ts: 1234567890}`
   - `ingestion/tasks.py` receives message
   - Creates `Tick` object and saves to database

2. **Analytics Request**:
   - React calls `GET /api/analytics/pair/?symbol_x=BTCUSDT&symbol_y=ETHUSDT&...`
   - `analytics/views.py` fetches ticks from database
   - Resamples to requested timeframe
   - Computes OLS, spread, z-score, correlation
   - Returns JSON response

3. **Visualization**:
   - React receives JSON
   - `PairAnalytics.js` component uses Plotly to render charts
   - Charts update every 2 seconds (polling)

4. **Alert Evaluation**:
   - Background task calls `POST /api/alerts/evaluate/` every 5 seconds
   - For each active alert, computes pair analytics
   - If z-score exceeds threshold, creates `AlertEvent`
   - React polls and displays new events

## Performance Considerations

- **Database Indexes**: `(symbol, ts)` index for fast queries
- **Batch Inserts**: Ticks inserted in batches (100 items or 0.5s)
- **Rolling Windows**: Efficient pandas rolling operations
- **Polling Intervals**: Balanced between real-time feel and server load
- **Frontend Caching**: React components cache data for 2 seconds

## Security Notes

- CORS enabled for localhost:3000 (React dev server)
- No authentication implemented (add Django auth for production)
- SQLite file permissions should be restricted in production
- WebSocket connection to Binance is read-only (no API keys needed)



