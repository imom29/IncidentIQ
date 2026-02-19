import React, { useState } from 'react';
import { useNavigate, Link } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import { useTheme } from '../context/ThemeContext';
import { Shield, AlertTriangle, Moon, Sun } from 'lucide-react';

const ROLES = [
  { value: 'viewer', label: 'Viewer', desc: 'Can view incidents' },
  { value: 'engineer', label: 'Engineer', desc: 'Can create & manage incidents' },
  { value: 'admin', label: 'Admin', desc: 'Full access including user management' },
];

function Register() {
  const { register } = useAuth();
  const { isDark, toggleTheme } = useTheme();
  const navigate = useNavigate();
  const [username, setUsername] = useState('');
  const [password, setPassword] = useState('');
  const [confirmPassword, setConfirmPassword] = useState('');
  const [displayName, setDisplayName] = useState('');
  const [role, setRole] = useState('viewer');
  const [error, setError] = useState(null);
  const [submitting, setSubmitting] = useState(false);

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!username.trim() || !password.trim()) {
      setError('Username and password are required');
      return;
    }
    if (password !== confirmPassword) {
      setError('Passwords do not match');
      return;
    }
    if (password.length < 6) {
      setError('Password must be at least 6 characters');
      return;
    }
    try {
      setSubmitting(true);
      setError(null);
      await register(username, password, role, displayName || undefined);
      navigate('/');
    } catch (err) {
      setError(err.message);
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="auth-container">
      <div style={{ width: '100%', maxWidth: 420 }}>
        <div className="auth-theme-toggle">
          <button onClick={toggleTheme} className="button button-ghost theme-toggle" title={isDark ? 'Switch to light mode' : 'Switch to dark mode'}>
            {isDark ? <Sun size={16} /> : <Moon size={16} />}
          </button>
        </div>
        <div className="auth-brand">
          <div className="auth-logo"><Shield size={26} /></div>
          <h1>IncidentIQ</h1>
          <p>Incident Management Platform</p>
        </div>

        <div className="auth-card">
          <h2>Create Account</h2>
          <p className="auth-subtitle">Join the team</p>

          {error && <div className="error"><AlertTriangle size={14} /> {error}</div>}

          <form onSubmit={handleSubmit}>
            <div className="form-group">
              <label htmlFor="username">Username</label>
              <input
                id="username"
                type="text"
                value={username}
                onChange={(e) => setUsername(e.target.value)}
                placeholder="Choose a username"
                disabled={submitting}
                autoFocus
              />
            </div>
            <div className="form-group">
              <label htmlFor="displayName">Full Name</label>
              <input
                id="displayName"
                type="text"
                value={displayName}
                onChange={(e) => setDisplayName(e.target.value)}
                placeholder="Jane Smith"
                disabled={submitting}
              />
            </div>
            <div className="form-group">
              <label htmlFor="password">Password</label>
              <input
                id="password"
                type="password"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                placeholder="Min. 6 characters"
                disabled={submitting}
              />
            </div>
            <div className="form-group">
              <label htmlFor="confirmPassword">Confirm Password</label>
              <input
                id="confirmPassword"
                type="password"
                value={confirmPassword}
                onChange={(e) => setConfirmPassword(e.target.value)}
                placeholder="Re-enter your password"
                disabled={submitting}
              />
            </div>
            <div className="form-group">
              <label>Role</label>
              <div className="role-selector">
                {ROLES.map((r) => (
                  <label
                    key={r.value}
                    className={`role-option ${role === r.value ? 'role-option-selected' : ''}`}
                  >
                    <input
                      type="radio"
                      name="role"
                      value={r.value}
                      checked={role === r.value}
                      onChange={(e) => setRole(e.target.value)}
                      disabled={submitting}
                    />
                    <span className="role-label">{r.label}</span>
                    <span className="role-desc">{r.desc}</span>
                  </label>
                ))}
              </div>
            </div>
            <button type="submit" className="button auth-button" disabled={submitting}>
              {submitting ? 'Creating account…' : 'Create Account'}
            </button>
          </form>

          <p className="auth-footer">
            Already have an account? <Link to="/login">Sign in</Link>
          </p>
        </div>
      </div>
    </div>
  );
}

export default Register;
