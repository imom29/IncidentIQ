import React, { useState, useEffect, useRef, useCallback } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import {
  Bell,
  UserPlus,
  ArrowRightLeft,
  MessageSquare,
  Flame,
  RotateCcw,
  CheckCheck,
} from 'lucide-react';

const POLL_INTERVAL = 30_000; // 30 seconds

const TYPE_META = {
  assigned:       { icon: UserPlus,      color: 'var(--status-open)' },
  status_changed: { icon: ArrowRightLeft, color: 'var(--status-in-progress)' },
  comment_added:  { icon: MessageSquare,  color: 'var(--severity-medium)' },
  priority_changed: { icon: Flame,        color: 'var(--severity-high)' },
  reopened:       { icon: RotateCcw,      color: 'var(--severity-critical)' },
};

function timeAgo(dateStr) {
  const diff = Date.now() - new Date(dateStr).getTime();
  const mins = Math.floor(diff / 60000);
  if (mins < 1) return 'just now';
  if (mins < 60) return `${mins}m ago`;
  const hrs = Math.floor(mins / 60);
  if (hrs < 24) return `${hrs}h ago`;
  const days = Math.floor(hrs / 24);
  return `${days}d ago`;
}

function NotificationBell() {
  const { authFetch } = useAuth();
  const navigate = useNavigate();
  const [unreadCount, setUnreadCount] = useState(0);
  const [notifications, setNotifications] = useState([]);
  const [open, setOpen] = useState(false);
  const [loading, setLoading] = useState(false);
  const dropdownRef = useRef(null);

  // Poll for unread count
  const fetchUnreadCount = useCallback(async () => {
    try {
      const res = await authFetch('/api/v1/notifications/unread-count');
      if (res.ok) {
        const data = await res.json();
        setUnreadCount(data.unread_count);
      }
    } catch {
      // silent
    }
  }, [authFetch]);

  useEffect(() => {
    fetchUnreadCount();
    const id = setInterval(fetchUnreadCount, POLL_INTERVAL);
    return () => clearInterval(id);
  }, [fetchUnreadCount]);

  // Fetch full list when dropdown opens
  const fetchNotifications = useCallback(async () => {
    setLoading(true);
    try {
      const res = await authFetch('/api/v1/notifications?limit=20');
      if (res.ok) {
        const data = await res.json();
        setNotifications(data.notifications);
        setUnreadCount(data.unread_count);
      }
    } catch {
      // silent
    } finally {
      setLoading(false);
    }
  }, [authFetch]);

  const toggleOpen = () => {
    const next = !open;
    setOpen(next);
    if (next) fetchNotifications();
  };

  // Close dropdown when clicking outside
  useEffect(() => {
    function handleClickOutside(e) {
      if (dropdownRef.current && !dropdownRef.current.contains(e.target)) {
        setOpen(false);
      }
    }
    if (open) document.addEventListener('mousedown', handleClickOutside);
    return () => document.removeEventListener('mousedown', handleClickOutside);
  }, [open]);

  const markRead = async (notificationId) => {
    try {
      await authFetch(`/api/v1/notifications/${notificationId}/read`, {
        method: 'PATCH',
      });
      setNotifications((prev) =>
        prev.map((n) =>
          n.notification_id === notificationId ? { ...n, is_read: true } : n
        )
      );
      setUnreadCount((c) => Math.max(0, c - 1));
    } catch {
      // silent
    }
  };

  const markAllRead = async () => {
    try {
      await authFetch('/api/v1/notifications/read-all', { method: 'PATCH' });
      setNotifications((prev) => prev.map((n) => ({ ...n, is_read: true })));
      setUnreadCount(0);
    } catch {
      // silent
    }
  };

  const handleClick = (notification) => {
    if (!notification.is_read) markRead(notification.notification_id);
    if (notification.incident_id) {
      navigate(`/incidents/${notification.incident_id}`);
      setOpen(false);
    }
  };

  return (
    <div className="notif-wrapper" ref={dropdownRef}>
      <button
        className="button button-ghost notif-bell"
        onClick={toggleOpen}
        title="Notifications"
      >
        <Bell size={16} />
        {unreadCount > 0 && (
          <span className="notif-badge">
            {unreadCount > 99 ? '99+' : unreadCount}
          </span>
        )}
      </button>

      {open && (
        <div className="notif-dropdown">
          <div className="notif-header">
            <span className="notif-title">Notifications</span>
            {unreadCount > 0 && (
              <button className="notif-mark-all" onClick={markAllRead}>
                <CheckCheck size={13} /> Mark all read
              </button>
            )}
          </div>

          <div className="notif-list">
            {loading && notifications.length === 0 && (
              <div className="notif-empty">Loading…</div>
            )}

            {!loading && notifications.length === 0 && (
              <div className="notif-empty">No notifications yet</div>
            )}

            {notifications.map((n) => {
              const meta = TYPE_META[n.notification_type] || TYPE_META.assigned;
              const Icon = meta.icon;
              return (
                <button
                  key={n.notification_id}
                  className={`notif-item${n.is_read ? '' : ' notif-unread'}`}
                  onClick={() => handleClick(n)}
                >
                  <div
                    className="notif-icon"
                    style={{ color: meta.color }}
                  >
                    <Icon size={14} />
                  </div>
                  <div className="notif-body">
                    <span className="notif-item-title">{n.title}</span>
                    <span className="notif-msg">{n.message}</span>
                    <span className="notif-time">{timeAgo(n.created_at)}</span>
                  </div>
                  {!n.is_read && (
                    <div className="notif-dot" title="Unread" />
                  )}
                </button>
              );
            })}
          </div>
        </div>
      )}
    </div>
  );
}

export default NotificationBell;
