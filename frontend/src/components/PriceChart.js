import React, { useState, useEffect } from 'react';
import Plot from 'react-plotly.js';
import axios from 'axios';
import { API_BASE_URL } from '../config';

function PriceChart({ symbols, timeframe, lookbackMinutes, refreshKey, onError }) {
  const [priceData, setPriceData] = useState([]);
  const [stats, setStats] = useState({});
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const fetchData = async () => {
      setLoading(true);
      try {
        const promises = symbols.map(async (symbol) => {
          const response = await axios.get(`${API_BASE_URL}/api/analytics/symbol/${symbol}/series/`, {
            params: {
              timeframe: timeframe,
              lookback_minutes: lookbackMinutes,
            },
          });
          return { symbol, data: response.data.data };
        });

        const results = await Promise.all(promises);
        setPriceData(results);

        // Fetch stats
        const statsPromises = symbols.map(async (symbol) => {
          const response = await axios.get(`${API_BASE_URL}/api/analytics/symbol/${symbol}/stats/`, {
            params: {
              timeframe: timeframe,
              lookback_minutes: lookbackMinutes,
            },
          });
          return { symbol, stats: response.data };
        });

        const statsResults = await Promise.all(statsPromises);
        const statsMap = {};
        statsResults.forEach(({ symbol, stats }) => {
          statsMap[symbol] = stats;
        });
        setStats(statsMap);
      } catch (error) {
        console.error('Error fetching price data:', error);
        // Check if it's a 404 (no data) vs connection error
        if (error.response && error.response.status === 404) {
          if (onError) onError('No data available yet. Waiting for Binance data ingestion...');
        } else if (error.code === 'ECONNREFUSED' || error.message.includes('Network Error')) {
          if (onError) onError('Cannot connect to backend API. Make sure Django server is running on http://localhost:8000');
        } else {
          if (onError) onError(`Failed to fetch price data: ${error.message}`);
        }
      } finally {
        setLoading(false);
      }
    };

    fetchData();
    
    // Cleanup function to prevent memory leaks
    return () => {
      // Cancel any pending requests if component unmounts
    };
  }, [symbols, timeframe, lookbackMinutes, refreshKey, onError]);

  if (loading) {
    return (
      <div className="chart-container">
        <h3>Price Overview</h3>
        <div className="loading">Loading price data...</div>
        <div style={{ fontSize: '12px', color: '#666', marginTop: '10px' }}>
          If this takes too long, make sure the backend is running and data ingestion has started.
        </div>
      </div>
    );
  }

  // Show helpful message if no data
  if (priceData.length === 0 || priceData.every(({ data }) => !data || data.length === 0)) {
    return (
      <div className="chart-container">
        <h3>Price Overview</h3>
        <div className="loading">
          <p>No price data available yet.</p>
          <p style={{ fontSize: '14px', marginTop: '10px' }}>
            Waiting for Binance WebSocket data ingestion to start...
            <br />
            This usually takes 10-30 seconds after the backend starts.
          </p>
        </div>
      </div>
    );
  }

  const traces = priceData
    .filter(({ data }) => data && data.length > 0)
    .map(({ symbol, data }) => ({
      x: data.map((d) => d.ts),
      y: data.map((d) => d.price),
      type: 'scatter',
      mode: 'lines',
      name: symbol,
    }));

  return (
    <div>
      <div className="metrics-grid">
        {Object.entries(stats).map(([symbol, s]) => (
          <div key={symbol} className="metric-card">
            <h4>{symbol}</h4>
            <div className="value">{s.last_price?.toFixed(4) || 'N/A'}</div>
            <div style={{ fontSize: '12px', color: '#666', marginTop: '5px' }}>
              Mean: {s.mean?.toFixed(4)} | Std: {s.std?.toFixed(4)}
            </div>
          </div>
        ))}
      </div>

      <div className="chart-container">
        <h3>Price Chart</h3>
        {traces.length > 0 ? (
          <Plot
            data={traces}
            layout={{
              title: 'Prices (resampled)',
              xaxis: { title: 'Time' },
              yaxis: { title: 'Price' },
              hovermode: 'x unified',
              height: 400,
            }}
            config={{ responsive: true, displayModeBar: true }}
          />
        ) : (
          <div className="loading">No data to display yet. Waiting for data ingestion...</div>
        )}
      </div>
    </div>
  );
}

export default PriceChart;

