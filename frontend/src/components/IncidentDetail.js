import React, { useState, useEffect, useCallback } from 'react';
import { useParams, Link } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import CommentSection from './CommentSection';
import ActivityTimeline from './ActivityTimeline';
import {
  ArrowLeft,
  AlertTriangle,
  User,
  Activity,
  Calendar,
  Play,
  CheckCircle2,
  XCircle,
  RotateCcw,
  UserPlus,
} from 'lucide-react';

const API_BASE = '/api/v1';
const PRIORITY_OPTIONS = ['low', 'medium', 'high', 'critical'];

function IncidentDetail() {
  const { id } = useParams();
  const { authFetch, canModify, isAdmin } = useAuth();
  const [incident, setIncident] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [assigning, setAssigning] = useState(false);
  const [engineerName, setEngineerName] = useState('');
  const [engineers, setEngineers] = useState([]);
  const [transitioning, setTransitioning] = useState(false);
  const [changingPriority, setChangingPriority] = useState(false);

  const fetchIncident = useCallback(async () => {
    try {
      setLoading(true);
      const response = await authFetch(`${API_BASE}/incidents/${id}`);
      if (!response.ok) {
        const errorData = await response.json();
        throw new Error(errorData.message || 'Failed to fetch incident');
      }
      setIncident(await response.json());
      setError(null);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }, [authFetch, id]);

  useEffect(() => { fetchIncident(); }, [fetchIncident]);

  // Fetch list of engineers for the assignment dropdown
  useEffect(() => {
    const fetchEngineers = async () => {
      try {
        const res = await authFetch(`${API_BASE}/engineers`);
        if (res.ok) {
          setEngineers(await res.json());
        }
      } catch (err) {
        // silently fail — dropdown will just be empty
      }
    };
    fetchEngineers();
  }, [authFetch]);

  const handleAssign = async (e) => {
    e.preventDefault();
    if (!engineerName) { setError('Please select an engineer'); return; }
    try {
      setAssigning(true);
      const res = await authFetch(`${API_BASE}/incidents/${id}/assign`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ engineer: engineerName }),
      });
      if (!res.ok) { const d = await res.json(); throw new Error(d.message || 'Failed to assign'); }
      setEngineerName('');
      await fetchIncident();
      setError(null);
    } catch (err) { setError(err.message); }
    finally { setAssigning(false); }
  };

  const handleTransition = async (transition) => {
    try {
      setTransitioning(true);
      const res = await authFetch(`${API_BASE}/incidents/${id}/transition/${transition}`, {
        method: 'POST', headers: { 'Content-Type': 'application/json' },
      });
      if (!res.ok) { const d = await res.json(); throw new Error(d.message || `Failed to ${transition}`); }
      await fetchIncident();
      setError(null);
    } catch (err) { setError(err.message); }
    finally { setTransitioning(false); }
  };

  const handleReopen = async () => {
    try {
      setTransitioning(true);
      const res = await authFetch(`${API_BASE}/incidents/${id}/reopen`, {
        method: 'POST', headers: { 'Content-Type': 'application/json' },
      });
      if (!res.ok) { const d = await res.json(); throw new Error(d.message || 'Failed to reopen'); }
      await fetchIncident();
      setError(null);
    } catch (err) { setError(err.message); }
    finally { setTransitioning(false); }
  };

  const handlePriorityChange = async (newPriority) => {
    if (newPriority === incident.priority) return;
    try {
      setChangingPriority(true);
      setError(null);
      const res = await authFetch(`${API_BASE}/incidents/${id}/priority`, {
        method: 'PUT',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ priority: newPriority }),
      });
      if (!res.ok) { const d = await res.json(); throw new Error(d.message || 'Failed to change priority'); }
      await fetchIncident();
    } catch (err) { setError(err.message); }
    finally { setChangingPriority(false); }
  };

  const getStatusClass = (s) => `status-badge status-${s.replace('_', '-')}`;
  const getPriorityClass = (p) => `priority-badge priority-${p}`;
  const formatStatus = (s) => s === 'in_progress' ? 'In Progress' : s.charAt(0).toUpperCase() + s.slice(1);
  const transitionMeta = {
    'move_to_in_progress': { label: 'Move to In Progress', icon: <Play size={14} /> },
    'resolve': { label: 'Mark Resolved', icon: <CheckCircle2 size={14} /> },
    'close': { label: 'Close Incident', icon: <XCircle size={14} /> },
  };
  const getTransitionLabel = (t) => transitionMeta[t]?.label || t;
  const getTransitionIcon = (t) => transitionMeta[t]?.icon || null;

  if (loading) return <div className="loading"><div className="spinner"></div></div>;

  if (!incident) {
    return (
      <div>
        <Link to="/" className="back-link"><ArrowLeft size={14} /> Back to List</Link>
        <div className="error"><AlertTriangle size={14} /> Incident not found</div>
      </div>
    );
  }

  return (
    <div>
      <Link to="/" className="back-link"><ArrowLeft size={14} /> Back to List</Link>
      {error && <div className="error"><AlertTriangle size={14} /> {error}</div>}

      <div className="detail-view">
        <h2>{incident.title}</h2>

        {/* Badges row */}
        <div className="detail-badges">
          <span className={getPriorityClass(incident.priority || 'medium')}>
            {incident.priority || 'medium'}
          </span>
          <span className={getStatusClass(incident.status)}>
            {formatStatus(incident.status)}
          </span>
          {canModify && incident.status !== 'closed' && (
            <select
              value={incident.priority || 'medium'}
              onChange={(e) => handlePriorityChange(e.target.value)}
              disabled={changingPriority}
              className="priority-select"
              title="Change priority"
            >
              {PRIORITY_OPTIONS.map((p) => (
                <option key={p} value={p}>{p.charAt(0).toUpperCase() + p.slice(1)}</option>
              ))}
            </select>
          )}
        </div>

        {/* Meta grid */}
        <div className="detail-meta-grid">
          <div className="meta-item">
            <span className="meta-label"><User size={12} /> Engineer</span>
            <strong>{incident.assigned_engineer || 'Unassigned'}</strong>
          </div>
          <div className="meta-item">
            <span className="meta-label"><Activity size={12} /> Events</span>
            <strong>{incident.event_count}</strong>
          </div>
          <div className="meta-item full-width">
            <span className="meta-label"><Calendar size={12} /> Timeline</span>
            <span>Created {new Date(incident.created_at).toLocaleString()} · Updated {new Date(incident.updated_at).toLocaleString()}</span>
          </div>
        </div>

        <hr className="separator" />

        {/* Description */}
        <div className="detail-section">
          <h3>Description</h3>
          <p>{incident.description}</p>
        </div>

        <hr className="separator" />

        {/* Actions */}
        <div className="detail-section">
          {/* Assign / Reassign engineer */}
          {canModify && incident.status !== 'closed' && (
            <>
              <h3><UserPlus size={16} /> {incident.assigned_engineer ? 'Reassign Engineer' : 'Assign Engineer'}</h3>
              <form onSubmit={handleAssign} className="assign-form">
                <select
                  value={engineerName}
                  onChange={(e) => setEngineerName(e.target.value)}
                  disabled={assigning}
                >
                  <option value="">-- Select Engineer --</option>
                  {engineers
                    .filter((eng) => eng.display_name !== incident.assigned_engineer)
                    .map((eng) => (
                      <option key={eng.user_id} value={eng.display_name}>
                        {eng.display_name}
                      </option>
                    ))}
                </select>
                <button type="submit" className="button" disabled={assigning || !engineerName}>
                  {assigning ? 'Assigning…' : incident.assigned_engineer ? 'Reassign' : 'Assign'}
                </button>
              </form>
            </>
          )}

          {/* Status transitions */}
          {canModify && incident.valid_transitions && incident.valid_transitions.length > 0 && (
            <>
              <h3>Actions</h3>
              <div className="detail-actions">
                {incident.valid_transitions.map((transition) => (
                  <button
                    key={transition}
                    onClick={() => handleTransition(transition)}
                    className={`button ${transition === 'resolve' ? 'button-success' : 'button-outline'}`}
                    disabled={transitioning}
                  >
                    {getTransitionIcon(transition)} {getTransitionLabel(transition)}
                  </button>
                ))}
              </div>
            </>
          )}

          {/* Reopen */}
          {isAdmin && incident.status === 'closed' && (
            <>
              <h3>Admin Actions</h3>
              <button onClick={handleReopen} className="button button-danger" disabled={transitioning}>
                <RotateCcw size={14} /> Reopen Incident
              </button>
            </>
          )}
        </div>
      </div>

      {/* Activity Timeline */}
      <ActivityTimeline incidentId={id} />

      {/* Comments */}
      <CommentSection incidentId={id} />
    </div>
  );
}

export default IncidentDetail;

