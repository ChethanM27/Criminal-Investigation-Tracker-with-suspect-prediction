import { NavLink, Outlet, Navigate } from 'react-router-dom';
import { LayoutGrid, FolderOpen, Users, Search, LogOut, ShieldHalf, BrainCircuit } from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import './Layout.css';

const NAV_ITEMS = [
  { to: '/', label: 'Dashboard', icon: LayoutGrid, end: true },
  { to: '/cases', label: 'Cases', icon: FolderOpen },
  { to: '/suspects', label: 'Suspects', icon: Users },
  { to: '/investigate', label: 'Investigate', icon: Search },
  { to: '/model-insights', label: 'Model Insights', icon: BrainCircuit },
];

export default function Layout() {
  const { isAuthenticated, username, role, badgeNumber, logout } = useAuth();

  if (!isAuthenticated) return <Navigate to="/login" replace />;

  const roleLabel = role === 'SUPERVISOR' ? 'Supervisor' : role === 'ADMIN' ? 'Administrator' : 'Officer';

  return (
    <div className="shell">
      <aside className="shell__sidebar">
        <div className="shell__brand">
          <ShieldHalf size={22} strokeWidth={2} color="var(--amber)" />
          <div>
            <div className="shell__brand-name">Casework</div>
            <div className="shell__brand-sub eyebrow">Investigation OS</div>
          </div>
        </div>

        <nav className="shell__nav">
          {NAV_ITEMS.map(({ to, label, icon: Icon, end }) => (
            <NavLink
              key={to}
              to={to}
              end={end}
              className={({ isActive }) => `shell__nav-item${isActive ? ' shell__nav-item--active' : ''}`}
            >
              <Icon size={17} strokeWidth={2} />
              <span>{label}</span>
            </NavLink>
          ))}
        </nav>

        <div className="shell__footer">
          <div className="shell__officer">
            <div className="shell__officer-dot" />
            <div>
              <div className="shell__officer-name">{username}</div>
              <div className="eyebrow" style={{ color: 'var(--text-muted)' }}>
                {roleLabel}{badgeNumber ? ` · ${badgeNumber}` : ''}
              </div>
            </div>
          </div>
          <button className="shell__logout" onClick={logout} title="Sign out">
            <LogOut size={16} />
          </button>
        </div>
      </aside>

      <main className="shell__main scrollbar-slim">
        <Outlet />
      </main>
    </div>
  );
}
