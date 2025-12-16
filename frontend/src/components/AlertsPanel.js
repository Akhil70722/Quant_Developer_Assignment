import React, { useState, useEffect } from 'react';
import axios from 'axios';
import { API_BASE_URL } from '../config';

function AlertsPanel({ refreshKey }) {
  const [alerts, setAlerts] = useState([]);
  const [events, setEvents] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const fetchData = async () => {
      try {
        const [alertsRes, eventsRes] = await Promise.all([
          axios.get(`${API_BASE_URL}/api/alerts/`),
          axios.get(`${API_BASE_URL}/api/alerts/events/`, {
            params: { lookback_seconds: 3600 },
          }),
        ]);
        setAlerts(alertsRes.data);
        setEvents(eventsRes.data);
      } catch (error) {
        console.error('Error fetching alerts:', error);
      } finally {
        setLoading(false);
      }
    };

    fetchData();
  }, [refreshKey]);

  const handleToggleAlert = async (alertId, currentActive) => {
    try {
      await axios.patch(`${API_BASE_URL}/api/alerts/${alertId}/`, {
        active: !currentActive,
      });
      // Refresh alerts
      const response = await axios.get(`${API_BASE_URL}/api/alerts/`);
      setAlerts(response.data);
    } catch (error) {
      console.error('Error toggling alert:', error);
    }
  };

  const handleDeleteAlert = async (alertId) => {
    if (!window.confirm('Are you sure you want to delete this alert?')) {
      return;
    }
    try {
      await axios.delete(`${API_BASE_URL}/api/alerts/${alertId}/`);
      const response = await axios.get(`${API_BASE_URL}/api/alerts/`);
      setAlerts(response.data);
    } catch (error) {
      console.error('Error deleting alert:', error);
    }
  };

  if (loading) {
    return (
      <div className="chart-container">
        <h3>Alerts & Recent Triggers</h3>
        <div className="loading">Loading alerts...</div>
      </div>
    );
  }

  return (
    <div>
      <div className="table-container">
        <h3>Alerts</h3>
        {alerts.length === 0 ? (
          <p>No alerts defined yet.</p>
        ) : (
          <table>
            <thead>
              <tr>
                <th>ID</th>
                <th>Symbol X</th>
                <th>Symbol Y</th>
                <th>Threshold</th>
                <th>Direction</th>
                <th>Window</th>
                <th>Timeframe</th>
                <th>Active</th>
                <th>Actions</th>
              </tr>
            </thead>
            <tbody>
              {alerts.map((alert) => (
                <tr key={alert.id}>
                  <td>{alert.id}</td>
                  <td>{alert.symbol_x}</td>
                  <td>{alert.symbol_y}</td>
                  <td>{alert.threshold}</td>
                  <td>{alert.direction}</td>
                  <td>{alert.window}</td>
                  <td>{alert.timeframe}</td>
                  <td>{alert.active ? 'Yes' : 'No'}</td>
                  <td>
                    <button
                      className="btn"
                      onClick={() => handleToggleAlert(alert.id, alert.active)}
                      style={{ marginRight: '5px', fontSize: '12px', padding: '5px 10px' }}
                    >
                      {alert.active ? 'Deactivate' : 'Activate'}
                    </button>
                    <button
                      className="btn btn-danger"
                      onClick={() => handleDeleteAlert(alert.id)}
                      style={{ fontSize: '12px', padding: '5px 10px' }}
                    >
                      Delete
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>

      <div className="table-container">
        <h3>Recent Alert Triggers (Last Hour)</h3>
        {events.length === 0 ? (
          <p>No alert triggers in the last hour.</p>
        ) : (
          <table>
            <thead>
              <tr>
                <th>Time</th>
                <th>Alert ID</th>
                <th>Symbol X</th>
                <th>Symbol Y</th>
                <th>Z-score</th>
                <th>Threshold</th>
                <th>Direction</th>
              </tr>
            </thead>
            <tbody>
              {events.map((event) => (
                <tr key={event.id}>
                  <td>{new Date(event.ts * 1000).toLocaleString()}</td>
                  <td>{event.alert_id}</td>
                  <td>{event.symbol_x}</td>
                  <td>{event.symbol_y}</td>
                  <td>{event.zscore.toFixed(3)}</td>
                  <td>{event.threshold}</td>
                  <td>{event.direction}</td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>
    </div>
  );
}

export default AlertsPanel;



