import React, { useState, useEffect } from 'react';
import axios from 'axios';
import './App.css';
import Dashboard from './components/Dashboard';
import Sidebar from './components/Sidebar';
import { API_BASE_URL } from './config';

const DEFAULT_SYMBOLS = ['BTCUSDT', 'ETHUSDT', 'BNBUSDT'];

function App() {
  const [symbols] = useState(DEFAULT_SYMBOLS);
  const [selectedSymbolX, setSelectedSymbolX] = useState(DEFAULT_SYMBOLS[0]);
  const [selectedSymbolY, setSelectedSymbolY] = useState(DEFAULT_SYMBOLS[1]);
  const [timeframe, setTimeframe] = useState('1min');
  const [lookbackMinutes, setLookbackMinutes] = useState(60);
  const [window, setWindow] = useState(200);
  const [error, setError] = useState(null);

  // Check backend connection and start ingestion on mount
  useEffect(() => {
    const checkConnectionAndStart = async () => {
      // First, check if backend is reachable
      try {
        // Try a simple GET request to check connectivity
        const healthCheck = await axios.get(`${API_BASE_URL}/api/`, { timeout: 3000 });
        console.log('Backend health check:', healthCheck.data);
        setError(null); // Clear any previous errors
      } catch (err) {
        // If we can't reach the backend at all, show connection error
        if (err.code === 'ECONNREFUSED' || err.code === 'ERR_NETWORK' || err.message.includes('Network Error')) {
          setError('Cannot connect to backend API. Make sure Django server is running on http://localhost:8000');
          return; // Don't try to start ingestion if backend is unreachable
        }
        // 404 or other errors - backend might be starting up
        if (err.response && err.response.status === 404) {
          console.warn('Backend health check returned 404 - backend might be starting');
        } else {
          console.warn('Backend connection check failed:', err.message);
        }
      }

      // If we got here, backend is reachable, try to start ingestion
      try {
        const response = await axios.post(`${API_BASE_URL}/api/ingestion/start/`, {
          symbols: DEFAULT_SYMBOLS,
        }, { timeout: 5000 });
        console.log('Ingestion started:', response.data);
        setError(null); // Clear any previous errors
      } catch (err) {
        console.error('Failed to start ingestion:', err);
        if (err.code === 'ECONNREFUSED' || err.code === 'ERR_NETWORK' || err.message.includes('Network Error')) {
          setError('Cannot connect to backend API. Make sure Django server is running on http://localhost:8000');
        } else if (err.response) {
          // Backend responded but with an error - ingestion might already be running
          console.log('Ingestion start response:', err.response.status, err.response.data);
          setError(null); // Clear error - backend is reachable
        } else {
          setError(`Failed to start ingestion: ${err.message}`);
        }
      }
    };
    
    checkConnectionAndStart();
  }, []);

  return (
    <div className="app">
      <div className="container">
        <div className="header">
          <h1>Quant Tick Analytics Dashboard</h1>
          <p>Real-time helper analytics for stat arb / pair trading using Binance tick data</p>
        </div>

        {error && <div className="error">{error}</div>}

        <div style={{ display: 'grid', gridTemplateColumns: '300px 1fr', gap: '20px' }}>
          <Sidebar
            symbols={symbols}
            selectedSymbolX={selectedSymbolX}
            selectedSymbolY={selectedSymbolY}
            timeframe={timeframe}
            lookbackMinutes={lookbackMinutes}
            window={window}
            onSymbolXChange={setSelectedSymbolX}
            onSymbolYChange={setSelectedSymbolY}
            onTimeframeChange={setTimeframe}
            onLookbackMinutesChange={setLookbackMinutes}
            onWindowChange={setWindow}
          />

          <Dashboard
            symbolX={selectedSymbolX}
            symbolY={selectedSymbolY}
            timeframe={timeframe}
            lookbackMinutes={lookbackMinutes}
            window={window}
            symbols={symbols}
            onError={setError}
          />
        </div>
      </div>
    </div>
  );
}

export default App;

