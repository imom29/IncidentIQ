import React, { useState, useEffect, useCallback } from 'react';
import { useAuth } from '../context/AuthContext';
import {
  Clock,
  PlusCircle,
  UserPlus,
  ArrowRightLeft,
  RotateCcw,
  AlertTriangle,
  MessageSquare,
  CheckCircle2,
  XCircle,
  Play,
  Flame,
} from 'lucide-react';

const API_BASE = '/api/v1';

/* ------------------------------------------------------------------
   Maps event_type → icon, colour class, and human-readable label
   ------------------------------------------------------------------ */
const EVENT_META = {
  created: {
    icon: PlusCircle,
    cls: 'tl-created',
    label: () => 'Incident created',
  },
  assigned: {
    icon: UserPlus,
    cls: 'tl-assigned',
    label: (e) => `Assigned to ${e.assigned_engineer || 'an engineer'}`,
  },
  status_changed: {
    icon: ArrowRightLeft,
    cls: 'tl-status',
    label: (e) => {
      const fmt = (s) =>
        s === 'in_progress' ? 'In Progress' : s ? s.charAt(0).toUpperCase() + s.slice(1) : '?';
      return `Status changed from ${fmt(e.old_status)} to ${fmt(e.new_status)}`;
    },
    // Override icon per new_status
    iconForEvent: (e) => {
      if (e.new_status === 'in_progress') return Play;
      if (e.new_status === 'resolved') return CheckCircle2;
      if (e.new_status === 'closed') return XCircle;
      return ArrowRightLeft;
    },
    clsForEvent: (e) => {
      if (e.new_status === 'in_progress') return 'tl-progress';
      if (e.new_status === 'resolved') return 'tl-resolved';
      if (e.new_status === 'closed') return 'tl-closed';
      return 'tl-status';
    },
  },
  reopened: {
    icon: RotateCcw,
    cls: 'tl-reopened',
    label: () => 'Incident reopened',
  },
  priority_changed: {
    icon: Flame,
    cls: 'tl-priority',
    label: (e) => {
      const m = e.metadata || {};
      const fmt = (s) => (s ? s.charAt(0).toUpperCase() + s.slice(1) : '?');
      return `Priority changed from ${fmt(m.old_priority)} to ${fmt(m.new_priority)}`;
    },
  },
  comment_added: {
    icon: MessageSquare,
    cls: 'tl-comment',
    label: (e) => `${e.author_name || 'Someone'} commented`,
  },
};

/* ------------------------------------------------------------------
   Component
   ------------------------------------------------------------------ */
function ActivityTimeline({ incidentId }) {
  const { authFetch } = useAuth();
  const [items, setItems] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  const fetchTimeline = useCallback(async () => {
    try {
      setLoading(true);

      // Fetch events and comments in parallel
      const [eventsRes, commentsRes] = await Promise.all([
        authFetch(`${API_BASE}/incidents/${incidentId}/events`),
        authFetch(`${API_BASE}/incidents/${incidentId}/comments`),
      ]);

      const events = eventsRes.ok ? await eventsRes.json() : [];
      const comments = commentsRes.ok ? await commentsRes.json() : [];

      // Normalise into a unified shape
      const unified = [
        ...events.map((e) => ({
          id: e.event_id,
          type: e.event_type,
          timestamp: e.timestamp,
          data: e,
        })),
        ...comments.map((c) => ({
          id: c.comment_id,
          type: 'comment_added',
          timestamp: c.created_at,
          data: { ...c, author_name: c.author_name },
        })),
      ];

      // Sort chronologically (oldest → newest)
      unified.sort((a, b) => new Date(a.timestamp) - new Date(b.timestamp));

      setItems(unified);
      setError(null);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }, [authFetch, incidentId]);

  useEffect(() => {
    fetchTimeline();
  }, [fetchTimeline]);

  /* ----- Helpers ----- */

  const formatTime = (ts) => {
    const d = new Date(ts);
    const now = new Date();
    const diffMs = now - d;
    const diffMin = Math.floor(diffMs / 60000);
    const diffHr = Math.floor(diffMin / 60);
    const diffDay = Math.floor(diffHr / 24);

    if (diffMin < 1) return 'Just now';
    if (diffMin < 60) return `${diffMin}m ago`;
    if (diffHr < 24) return `${diffHr}h ago`;
    if (diffDay < 7) return `${diffDay}d ago`;
    return d.toLocaleDateString(undefined, { month: 'short', day: 'numeric', year: 'numeric' });
  };

  const renderItem = (item) => {
    const meta = EVENT_META[item.type] || EVENT_META.created;
    const IconComp = meta.iconForEvent ? meta.iconForEvent(item.data) : meta.icon;
    const cls = meta.clsForEvent ? meta.clsForEvent(item.data) : meta.cls;
    const label = meta.label(item.data);

    return (
      <div key={item.id} className="tl-item">
        <div className={`tl-dot ${cls}`}>
          <IconComp size={14} />
        </div>
        <div className="tl-content">
          <span className="tl-label">{label}</span>
          {item.type === 'comment_added' && item.data.content && (
            <p className="tl-comment-body">{item.data.content}</p>
          )}
          <span className="tl-time">{formatTime(item.timestamp)}</span>
        </div>
      </div>
    );
  };

  /* ----- Render ----- */

  return (
    <div className="timeline-section">
      <h3><Clock size={16} /> Activity Timeline</h3>

      {error && (
        <div className="error" style={{ marginBottom: 12 }}>
          <AlertTriangle size={14} /> {error}
        </div>
      )}

      {loading ? (
        <div className="loading" style={{ padding: 20 }}>
          <div className="spinner"></div>
        </div>
      ) : items.length === 0 ? (
        <p className="tl-empty">No activity recorded yet.</p>
      ) : (
        <div className="tl-list">
          {items.map(renderItem)}
        </div>
      )}
    </div>
  );
}

export default ActivityTimeline;
