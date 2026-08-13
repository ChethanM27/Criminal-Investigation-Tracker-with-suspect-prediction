import { useState } from 'react';
import { useNavigate, Navigate } from 'react-router-dom';
import { motion } from 'framer-motion';
import { ShieldHalf, ArrowRight } from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import './Login.css';

export default function Login() {
  const { login, error, loading, isAuthenticated } = useAuth();
  const [username, setUsername] = useState('');
  const [password, setPassword] = useState('');
  const navigate = useNavigate();

  if (isAuthenticated) return <Navigate to="/" replace />;

  const handleSubmit = async (e) => {
    e.preventDefault();
    const ok = await login(username, password);
    if (ok) navigate('/');
  };

  return (
    <div className="login">
      <div className="login__backdrop" />
      <motion.div
        className="login__card paper-card"
        initial={{ opacity: 0, y: 16 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.4, ease: 'easeOut' }}
      >
        <div className="login__mark">
          <ShieldHalf size={26} color="var(--text-on-paper)" strokeWidth={1.75} />
        </div>
        <div className="eyebrow" style={{ color: 'var(--amber-dim)' }}>Case Access · Restricted</div>
        <h1 className="login__title">Sign in to Casework</h1>
        <p className="login__sub">Enter your officer credentials to continue the investigation.</p>

        <form onSubmit={handleSubmit} className="login__form">
          <label className="login__label">
            Username
            <input
              className="login__input"
              value={username}
              onChange={(e) => setUsername(e.target.value)}
              autoFocus
              required
            />
          </label>
          <label className="login__label">
            Password
            <input
              className="login__input"
              type="password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              required
            />
          </label>

          {error && <div className="login__error">{error}</div>}

          <button className="btn btn-paper login__submit" type="submit" disabled={loading}>
            {loading ? 'Verifying…' : 'Sign in'}
            <ArrowRight size={16} />
          </button>
        </form>

        <div className="login__hint mono">demo · admin / admin12345</div>
      </motion.div>
    </div>
  );
}
