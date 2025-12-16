import React, { useState } from 'react';
import axios from 'axios';
import { API_BASE_URL } from '../config';

function Sidebar({
  symbols,
  selectedSymbolX,
  selectedSymbolY,
  timeframe,
  lookbackMinutes,
  window,
  onSymbolXChange,
  onSymbolYChange,
  onTimeframeChange,
  onLookbackMinutesChange,
  onWindowChange,
}) {
  const [alertThreshold, setAlertThreshold] = useState(2.0);
  const [alertDirection, setAlertDirection] = useState('above');
  const [alertMessage, setAlertMessage] = useState(null);

  const handleCreateAlert = async () => {
    try {
      const response = await axios.post(`${API_BASE_URL}/api/alerts/`, {
        symbol_x: selectedSymbolX,
        symbol_y: selectedSymbolY,
        threshold: alertThreshold,
        direction: alertDirection,
        window: window,
        timeframe: timeframe,
      });
      setAlertMessage({ type: 'success', text: `Alert #${response.data.id} created!` });
      setTimeout(() => setAlertMessage(null), 3000);
    } catch (error) {
      setAlertMessage({ type: 'error', text: 'Failed to create alert' });
      setTimeout(() => setAlertMessage(null), 3000);
    }
  };

  return (
    <div className="sidebar">
      <h3>Configuration</h3>

      <div className="form-group">
        <label>Symbol X</label>
        <select value={selectedSymbolX} onChange={(e) => onSymbolXChange(e.target.value)}>
          {symbols.map((sym) => (
            <option key={sym} value={sym}>{sym}</option>
          ))}
        </select>
      </div>

      <div className="form-group">
        <label>Symbol Y</label>
        <select value={selectedSymbolY} onChange={(e) => onSymbolYChange(e.target.value)}>
          {symbols.map((sym) => (
            <option key={sym} value={sym}>{sym}</option>
          ))}
        </select>
      </div>

      <div className="form-group">
        <label>Timeframe</label>
        <select value={timeframe} onChange={(e) => onTimeframeChange(e.target.value)}>
          <option value="tick">Tick</option>
          <option value="1s">1 Second</option>
          <option value="1min">1 Minute</option>
          <option value="5min">5 Minutes</option>
        </select>
      </div>

      <div className="form-group">
        <label>Lookback Window (minutes)</label>
        <input
          type="number"
          min="5"
          max="240"
          step="5"
          value={lookbackMinutes}
          onChange={(e) => onLookbackMinutesChange(parseInt(e.target.value))}
        />
      </div>

      <div className="form-group">
        <label>Rolling Window (points)</label>
        <input
          type="number"
          min="50"
          max="500"
          step="10"
          value={window}
          onChange={(e) => onWindowChange(parseInt(e.target.value))}
        />
      </div>

      <div className="divider" />

      <h3>Alerts</h3>

      <div className="form-group">
        <label>Z-score Threshold</label>
        <input
          type="number"
          step="0.5"
          value={alertThreshold}
          onChange={(e) => setAlertThreshold(parseFloat(e.target.value))}
        />
      </div>

      <div className="form-group">
        <label>Direction</label>
        <select value={alertDirection} onChange={(e) => setAlertDirection(e.target.value)}>
          <option value="above">Above</option>
          <option value="below">Below</option>
        </select>
      </div>

      <button className="btn btn-primary" onClick={handleCreateAlert} style={{ width: '100%' }}>
        Create Alert
      </button>

      {alertMessage && (
        <div className={alertMessage.type === 'success' ? 'success' : 'error'} style={{ marginTop: '10px' }}>
          {alertMessage.text}
        </div>
      )}
    </div>
  );
}

export default Sidebar;



