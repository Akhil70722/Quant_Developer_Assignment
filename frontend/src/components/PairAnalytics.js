import React, { useState, useEffect } from 'react';
import Plot from 'react-plotly.js';
import axios from 'axios';
import { API_BASE_URL } from '../config';

function PairAnalytics({ symbolX, symbolY, timeframe, lookbackMinutes, window, refreshKey, onError }) {
  const [analytics, setAnalytics] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const fetchAnalytics = async () => {
      setLoading(true);
      try {
        const response = await axios.get(`${API_BASE_URL}/api/analytics/pair/`, {
          params: {
            symbol_x: symbolX,
            symbol_y: symbolY,
            timeframe: timeframe,
            lookback_minutes: lookbackMinutes,
            window: window,
          },
        });
        setAnalytics(response.data);
      } catch (error) {
        console.error('Error fetching pair analytics:', error);
        // Check if it's a 404 (no data) vs connection error
        if (error.response && error.response.status === 404) {
          // Don't show error for 404 - it just means no data yet
          setAnalytics(null);
          // Optionally show a helpful message
          if (error.response.data?.detail) {
            console.log('Info:', error.response.data.detail);
          }
        } else if (error.code === 'ECONNREFUSED' || error.message.includes('Network Error')) {
          if (onError) onError('Cannot connect to backend API. Make sure Django server is running on http://localhost:8000');
        } else {
          const errorMsg = error.response?.data?.error || error.response?.data?.detail || error.message;
          if (onError) onError(`Failed to fetch pair analytics: ${errorMsg}`);
        }
      } finally {
        setLoading(false);
      }
    };

    fetchAnalytics();
    
    // Cleanup function to prevent memory leaks
    return () => {
      // Cancel any pending requests if component unmounts
    };
  }, [symbolX, symbolY, timeframe, lookbackMinutes, window, refreshKey, onError]);

  const handleExport = async () => {
    try {
      const response = await axios.get(`${API_BASE_URL}/api/analytics/export/`, {
        params: {
          symbol_x: symbolX,
          symbol_y: symbolY,
          timeframe: timeframe,
          lookback_minutes: lookbackMinutes,
          window: window,
        },
        responseType: 'blob',
      });

      const url = window.URL.createObjectURL(new Blob([response.data]));
      const link = document.createElement('a');
      link.href = url;
      link.setAttribute('download', `pair_analytics_${symbolX}_${symbolY}.csv`);
      document.body.appendChild(link);
      link.click();
      link.remove();
    } catch (error) {
      console.error('Error exporting data:', error);
      if (onError) onError('Failed to export data');
    }
  };

  if (loading) {
    return (
      <div className="chart-container">
        <h3>Pair Analytics</h3>
        <div className="loading">Loading analytics...</div>
      </div>
    );
  }

  if (!analytics || !analytics.latest_metrics) {
    return (
      <div className="chart-container">
        <h3>Pair Analytics</h3>
        <div className="loading">Insufficient data for pair analytics yet. Waiting for more ticks...</div>
      </div>
    );
  }

  const metrics = analytics.latest_metrics;

  return (
    <div>
      <div className="chart-container">
        <h3>Pair Analytics: {symbolX} / {symbolY}</h3>

        <div className="metrics-grid">
          <div className="metric-card">
            <h4>Spread</h4>
            <div className="value">{metrics.spread?.toFixed(6) || 'N/A'}</div>
          </div>
          <div className="metric-card">
            <h4>Z-score</h4>
            <div className="value">{metrics.zscore?.toFixed(3) || 'N/A'}</div>
          </div>
          <div className="metric-card">
            <h4>Rolling Correlation</h4>
            <div className="value">{metrics.rolling_corr?.toFixed(3) || 'N/A'}</div>
          </div>
          <div className="metric-card">
            <h4>Hedge Ratio</h4>
            <div className="value">{metrics.hedge_ratio?.toFixed(4) || 'N/A'}</div>
          </div>
        </div>

        <div style={{ marginBottom: '15px', fontSize: '14px', color: '#666' }}>
          ADF Stat: {metrics.adf_stat?.toFixed(3) || 'N/A'} | 
          ADF P-value: {metrics.adf_pvalue?.toFixed(4) || 'N/A'}
        </div>

        <button className="btn btn-primary" onClick={handleExport} style={{ marginBottom: '20px' }}>
          Download CSV Export
        </button>

        <Plot
          data={[
            {
              x: analytics.spread_series.map((d) => d.ts),
              y: analytics.spread_series.map((d) => d.value),
              type: 'scatter',
              mode: 'lines',
              name: 'Spread',
            },
          ]}
          layout={{
            title: 'Spread over time',
            xaxis: { title: 'Time' },
            yaxis: { title: 'Spread' },
            hovermode: 'x unified',
            height: 300,
          }}
          config={{ responsive: true, displayModeBar: true }}
        />

        <Plot
          data={[
            {
              x: analytics.zscore_series.map((d) => d.ts),
              y: analytics.zscore_series.map((d) => d.value),
              type: 'scatter',
              mode: 'lines',
              name: 'Z-score',
            },
            {
              x: analytics.zscore_series.map((d) => d.ts),
              y: Array(analytics.zscore_series.length).fill(2.0),
              type: 'scatter',
              mode: 'lines',
              line: { dash: 'dash', color: 'red' },
              name: 'Threshold +2',
              showlegend: false,
            },
            {
              x: analytics.zscore_series.map((d) => d.ts),
              y: Array(analytics.zscore_series.length).fill(-2.0),
              type: 'scatter',
              mode: 'lines',
              line: { dash: 'dash', color: 'red' },
              name: 'Threshold -2',
              showlegend: false,
            },
          ]}
          layout={{
            title: 'Spread Z-score over time',
            xaxis: { title: 'Time' },
            yaxis: { title: 'Z-score' },
            hovermode: 'x unified',
            height: 300,
          }}
          config={{ responsive: true, displayModeBar: true }}
        />

        {analytics.corr_series && analytics.corr_series.length > 0 && (
          <Plot
            data={[
              {
                x: analytics.corr_series.map((d) => d.ts),
                y: analytics.corr_series.map((d) => d.value),
                type: 'scatter',
                mode: 'lines',
                name: 'Rolling Correlation',
              },
            ]}
            layout={{
              title: 'Rolling Correlation',
              xaxis: { title: 'Time' },
              yaxis: { title: 'Correlation' },
              hovermode: 'x unified',
              height: 300,
            }}
            config={{ responsive: true, displayModeBar: true }}
          />
        )}
      </div>
    </div>
  );
}

export default PairAnalytics;

