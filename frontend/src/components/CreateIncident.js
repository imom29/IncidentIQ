import React, { useState } from 'react';
import { useNavigate, Link } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import { ArrowLeft, AlertTriangle, Circle } from 'lucide-react';

const API_BASE = '/api/v1';

const PRIORITIES = [
  { value: 'critical', label: 'Critical', color: '#ef4444' },
  { value: 'high',     label: 'High',     color: '#f97316' },
  { value: 'medium',   label: 'Medium',   color: '#eab308' },
  { value: 'low',      label: 'Low',      color: '#22c55e' },
];

function CreateIncident() {
  const { authFetch } = useAuth();
  const navigate = useNavigate();
  const [title, setTitle] = useState('');
  const [description, setDescription] = useState('');
  const [priority, setPriority] = useState('medium');
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState(null);

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!title.trim() || !description.trim()) {
      setError('Title and description are required');
      return;
    }
    try {
      setSubmitting(true);
      const response = await authFetch(`${API_BASE}/incidents`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ title, description, priority }),
      });
      if (!response.ok) {
        const errorData = await response.json();
        throw new Error(errorData.message || 'Failed to create incident');
      }
      const data = await response.json();
      navigate(`/incidents/${data.incident_id}`);
    } catch (err) {
      setError(err.message);
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div>
      <Link to="/" className="back-link"><ArrowLeft size={14} /> Back to List</Link>

      <div className="form-card">
        <h2 className="form-heading">Report New Incident</h2>

        {error && <div className="error"><AlertTriangle size={14} /> {error}</div>}

        <form onSubmit={handleSubmit}>
          <div className="form-group">
            <label htmlFor="title">Title</label>
            <input
              id="title"
              type="text"
              value={title}
              onChange={(e) => setTitle(e.target.value)}
              placeholder="Brief description of the incident"
              disabled={submitting}
              required
            />
          </div>

          <div className="form-group">
            <label htmlFor="description">Description</label>
            <textarea
              id="description"
              value={description}
              onChange={(e) => setDescription(e.target.value)}
              placeholder="Detailed description, steps to reproduce, impact..."
              disabled={submitting}
              required
            />
          </div>

          <div className="form-group">
            <label>Priority</label>
            <div className="priority-selector">
              {PRIORITIES.map((p) => (
                <label
                  key={p.value}
                  className={`priority-option priority-option-${p.value} ${priority === p.value ? 'priority-option-selected' : ''}`}
                >
                  <input
                    type="radio"
                    name="priority"
                    value={p.value}
                    checked={priority === p.value}
                    onChange={(e) => setPriority(e.target.value)}
                    disabled={submitting}
                  />
                  <Circle size={10} fill={p.color} stroke={p.color} /> {p.label}
                </label>
              ))}
            </div>
          </div>

          <div style={{ display: 'flex', gap: 10, paddingTop: 8 }}>
            <button
              type="button"
              className="button button-outline"
              onClick={() => navigate('/')}
              style={{ flex: 1 }}
            >
              Cancel
            </button>
            <button type="submit" className="button" disabled={submitting} style={{ flex: 1 }}>
              {submitting ? 'Creating…' : 'Create Incident'}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}

export default CreateIncident;

