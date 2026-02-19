import React from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import { useTheme } from '../context/ThemeContext';
import { Shield, List, PlusCircle, Users, LogOut, Moon, Sun } from 'lucide-react';
import NotificationBell from './NotificationBell';

function Navbar() {
  const { user, logout, isAdmin, canModify } = useAuth();
  const { isDark, toggleTheme } = useTheme();
  const navigate = useNavigate();

  const handleLogout = () => {
    logout();
    navigate('/login');
  };

  if (!user) {
    return null; // Auth pages handle their own branding
  }

  return (
    <header className="header">
      <div className="header-inner">
        <Link to="/" className="header-title">
          <div className="header-logo"><Shield size={18} /></div>
          <h1>IncidentIQ</h1>
        </Link>
        <nav className="header-nav">
          <Link to="/" className="nav-link"><List size={14} /> Incidents</Link>
          {canModify && <Link to="/incidents/new" className="nav-link"><PlusCircle size={14} /> New</Link>}
          {isAdmin && <Link to="/users" className="nav-link"><Users size={14} /> Users</Link>}
        </nav>
        <div className="header-user">
          <div className="user-info">
            <span className="user-name">{user.display_name || user.username}</span>
            <span className={`role-badge role-${user.role}`}>{user.role}</span>
          </div>
          <NotificationBell />
          <button onClick={toggleTheme} className="button button-ghost theme-toggle" title={isDark ? 'Switch to light mode' : 'Switch to dark mode'}>
            {isDark ? <Sun size={16} /> : <Moon size={16} />}
          </button>
          <button onClick={handleLogout} className="button button-logout">
            <LogOut size={14} /> Sign Out
          </button>
        </div>
      </div>
    </header>
  );
}

export default Navbar;
