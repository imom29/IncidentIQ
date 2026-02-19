import React, { useState, useEffect, useCallback, useMemo } from 'react';
import { Link } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import {
  AlertCircle,
  Clock,
  CheckCircle2,
  Flame,
  Plus,
  Search,
  AlertTriangle,
  Inbox,
  User,
  Calendar,
} from 'lucide-react';

const API_BASE = '/api/v1';

function IncidentList() {
  const { authFetch, canModify } = useAuth();
  const [incidents, setIncidents] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [search, setSearch] = useState('');
  const [statusFilter, setStatusFilter] = useState('all');
  const [priorityFilter, setPriorityFilter] = useState('all');

  const fetchIncidents = useCallback(async () => {
    try {
      setLoading(true);
      const response = await authFetch(`${API_BASE}/incidents`);
      if (!response.ok) throw new Error('Failed to fetch incidents');
      const data = await response.json();
      setIncidents(data);
      setError(null);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }, [authFetch]);

  useEffect(() => {
    fetchIncidents();
  }, [fetchIncidents]);

  // Stats
  const stats = useMemo(() => ({
    open: incidents.filter(i => i.status === 'open').length,
    inProgress: incidents.filter(i => i.status === 'in_progress').length,
    resolved: incidents.filter(i => i.status === 'resolved').length,
    critical: incidents.filter(i => (i.priority === 'critical') && i.status !== 'closed').length,
  }), [incidents]);

  // Filtered list
  const filtered = useMemo(() => {
    return incidents.filter(i => {
      if (statusFilter !== 'all' && i.status !== statusFilter) return false;
      if (priorityFilter !== 'all' && (i.priority || 'medium') !== priorityFilter) return false;
      if (search) {
        const q = search.toLowerCase();
        return i.title.toLowerCase().includes(q) || i.description.toLowerCase().includes(q);
      }
      return true;
    });
  }, [incidents, search, statusFilter, priorityFilter]);

  const getStatusClass = (status) => `status-badge status-${status.replace('_', '-')}`;
  const getPriorityClass = (priority) => `priority-badge priority-${priority || 'medium'}`;

  const formatStatus = (s) => s === 'in_progress' ? 'In Progress' : s.charAt(0).toUpperCase() + s.slice(1);

  if (loading) {
    return <div className="loading"><div className="spinner"></div></div>;
  }

  return (
    <div>
      {/* Page header */}
      <div className="page-header">
        <h2>Incidents</h2>
        {canModify && (
          <Link to="/incidents/new" className="button"><Plus size={16} /> New Incident</Link>
        )}
      </div>

      {error && <div className="error"><AlertTriangle size={14} /> {error}</div>}

      {/* Stats grid */}
      <div className="stats-grid">
        <div className="stat-card">
          <div className="stat-icon stat-icon-open"><AlertCircle size={18} /></div>
          <div>
            <div className="stat-value">{stats.open}</div>
            <div className="stat-label">Open</div>
          </div>
        </div>
        <div className="stat-card">
          <div className="stat-icon stat-icon-progress"><Clock size={18} /></div>
          <div>
            <div className="stat-value">{stats.inProgress}</div>
            <div className="stat-label">In Progress</div>
          </div>
        </div>
        <div className="stat-card">
          <div className="stat-icon stat-icon-resolved"><CheckCircle2 size={18} /></div>
          <div>
            <div className="stat-value">{stats.resolved}</div>
            <div className="stat-label">Resolved</div>
          </div>
        </div>
        <div className="stat-card">
          <div className="stat-icon stat-icon-critical"><Flame size={18} /></div>
          <div>
            <div className="stat-value">{stats.critical}</div>
            <div className="stat-label">Critical Active</div>
          </div>
        </div>
      </div>

      {/* Search + Filters */}
      <div className="controls-bar">
        <div className="search-input-wrap">
          <span className="search-icon"><Search size={14} /></span>
          <input
            type="text"
            className="search-input"
            placeholder="Search incidents..."
            value={search}
            onChange={(e) => setSearch(e.target.value)}
          />
        </div>
        <select
          className="filter-select"
          value={statusFilter}
          onChange={(e) => setStatusFilter(e.target.value)}
        >
          <option value="all">All Statuses</option>
          <option value="open">Open</option>
          <option value="in_progress">In Progress</option>
          <option value="resolved">Resolved</option>
          <option value="closed">Closed</option>
        </select>
        <select
          className="filter-select"
          value={priorityFilter}
          onChange={(e) => setPriorityFilter(e.target.value)}
        >
          <option value="all">All Priorities</option>
          <option value="critical">Critical</option>
          <option value="high">High</option>
          <option value="medium">Medium</option>
          <option value="low">Low</option>
        </select>
      </div>

      {/* Incident List */}
      {filtered.length === 0 ? (
        <div className="empty-state">
          <div className="empty-icon"><Inbox size={40} /></div>
          <p>{incidents.length === 0
            ? (canModify ? 'No incidents yet. Create your first one!' : 'No incidents found.')
            : 'No incidents match your filters.'
          }</p>
        </div>
      ) : (
        <div className="incident-list">
          {filtered.map((incident) => (
            <Link
              key={incident.incident_id}
              to={`/incidents/${incident.incident_id}`}
              style={{ textDecoration: 'none', color: 'inherit' }}
            >
              <div className="incident-card">
                <div className="badges-row">
                  <span className={getPriorityClass(incident.priority)}>
                    {(incident.priority || 'medium')}
                  </span>
                  <span className={getStatusClass(incident.status)}>
                    {formatStatus(incident.status)}
                  </span>
                </div>
                <h3>{incident.title}</h3>
                <p className="card-desc">{incident.description}</p>
                <div className="card-meta">
                  <span><User size={12} /> {incident.assigned_engineer || 'Unassigned'}</span>
                  <span><Calendar size={12} /> {new Date(incident.created_at).toLocaleDateString()}</span>
                </div>
              </div>
            </Link>
          ))}
        </div>
      )}
    </div>
  );
}

export default IncidentList;

