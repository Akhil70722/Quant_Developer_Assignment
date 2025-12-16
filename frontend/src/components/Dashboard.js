import React, { useState, useEffect } from 'react';
import axios from 'axios';
import { API_BASE_URL } from '../config';
import PriceChart from './PriceChart';
import PairAnalytics from './PairAnalytics';
import AlertsPanel from './AlertsPanel';

function Dashboard({ symbolX, symbolY, timeframe, lookbackMinutes, window, symbols, onError }) {
  const [refreshKey, setRefreshKey] = useState(0);

  // Auto-refresh every 5 seconds for real-time updates (reduced frequency to save memory)
  useEffect(() => {
    const interval = setInterval(() => {
      setRefreshKey((prev) => prev + 1);
    }, 5000);
    return () => clearInterval(interval);
  }, []);

  // Evaluate alerts periodically (reduced frequency)
  useEffect(() => {
    const evaluateAlerts = async () => {
      try {
        await axios.post(`${API_BASE_URL}/api/alerts/evaluate/`);
      } catch (err) {
        console.error('Failed to evaluate alerts:', err);
      }
    };

    const interval = setInterval(evaluateAlerts, 10000); // Every 10 seconds (reduced from 5)
    return () => clearInterval(interval);
  }, []);

  return (
    <div>
      <PriceChart
        symbols={symbols}
        timeframe={timeframe}
        lookbackMinutes={lookbackMinutes}
        refreshKey={refreshKey}
        onError={onError}
      />

      <div className="divider" />

      <PairAnalytics
        symbolX={symbolX}
        symbolY={symbolY}
        timeframe={timeframe}
        lookbackMinutes={lookbackMinutes}
        window={window}
        refreshKey={refreshKey}
        onError={onError}
      />

      <div className="divider" />

      <AlertsPanel refreshKey={refreshKey} />
    </div>
  );
}

export default Dashboard;


