import React, { useState, useEffect, useCallback } from 'react';
import { useAuth } from '../context/AuthContext';
import { MessageSquare, Send } from 'lucide-react';

const API_BASE = '/api/v1';

function CommentSection({ incidentId }) {
  const { authFetch, user } = useAuth();
  const [comments, setComments] = useState([]);
  const [newComment, setNewComment] = useState('');
  const [loading, setLoading] = useState(true);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState(null);

  const fetchComments = useCallback(async () => {
    try {
      setLoading(true);
      const res = await authFetch(`${API_BASE}/incidents/${incidentId}/comments`);
      if (!res.ok) throw new Error('Failed to load comments');
      const data = await res.json();
      setComments(data);
      setError(null);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }, [authFetch, incidentId]);

  useEffect(() => {
    fetchComments();
  }, [fetchComments]);

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!newComment.trim()) return;

    try {
      setSubmitting(true);
      setError(null);
      const res = await authFetch(`${API_BASE}/incidents/${incidentId}/comments`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ content: newComment }),
      });
      if (!res.ok) {
        const data = await res.json();
        throw new Error(data.message || 'Failed to add comment');
      }
      setNewComment('');
      await fetchComments();
    } catch (err) {
      setError(err.message);
    } finally {
      setSubmitting(false);
    }
  };

  const getInitial = (name) => (name ? name.charAt(0).toUpperCase() : '?');

  return (
    <div className="comment-section">
      <h3><MessageSquare size={16} /> Comments ({comments.length})</h3>

      {error && <div className="error" style={{ marginBottom: 12 }}>{error}</div>}

      {/* New comment form */}
      {user && (
        <form onSubmit={handleSubmit} className="comment-form">
          <div className="comment-input-row">
            <div className="comment-avatar">{getInitial(user.display_name || user.username)}</div>
            <textarea
              value={newComment}
              onChange={(e) => setNewComment(e.target.value)}
              placeholder="Add a comment…"
              disabled={submitting}
              rows={2}
              className="comment-textarea"
            />
          </div>
          <div className="comment-form-actions">
            <button
              type="submit"
              className="button"
              disabled={submitting || !newComment.trim()}
            >
              {submitting ? 'Posting…' : <><Send size={13} /> Post Comment</>}
            </button>
          </div>
        </form>
      )}

      {/* Comments list */}
      {loading ? (
        <div className="loading" style={{ padding: 20 }}><div className="spinner"></div></div>
      ) : comments.length === 0 ? (
        <p className="comment-empty">No comments yet. Be the first to comment!</p>
      ) : (
        <div className="comment-list">
          {comments.map((c) => (
            <div key={c.comment_id} className="comment-item">
              <div className="comment-avatar">{getInitial(c.author_name)}</div>
              <div className="comment-body">
                <div className="comment-header">
                  <span className="comment-author">{c.author_name}</span>
                  <span className="comment-time">
                    {new Date(c.created_at).toLocaleString()}
                  </span>
                </div>
                <div className="comment-content">{c.content}</div>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}

export default CommentSection;
