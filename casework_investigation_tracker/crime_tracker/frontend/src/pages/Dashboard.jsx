import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer, PieChart, Pie, Cell } from 'recharts';
import { Folder, ShieldAlert, Users, CheckCircle2 } from 'lucide-react';
import client from '../api/client';
import PageHeader from '../components/PageHeader';
import { SkeletonStatCards, SkeletonBlock } from '../components/Skeleton';
import EmptyState, { RetryButton } from '../components/EmptyState';
import './Dashboard.css';

const STATUS_COLORS = { OPEN: '#E8A33D', UNDER_INVESTIGATION: '#4FB6A8', CLOSED: '#5A9C6E', COLD: '#6B7488' };

function StatCard({ icon: Icon, label, value, accent }) {
  return (
    <div className="stat-card surface-card">
      <div className="stat-card__icon" style={{ color: accent }}>
        <Icon size={18} strokeWidth={2} />
      </div>
      <div className="stat-card__value">{value}</div>
      <div className="stat-card__label">{label}</div>
    </div>
  );
}

export default function Dashboard() {
  const [data, setData] = useState(null);
  const [error, setError] = useState(false);
  const [loading, setLoading] = useState(true);

  const load = () => {
    setLoading(true);
    setError(false);
    client.get('/dashboard/stats/')
      .then((r) => setData(r.data))
      .catch(() => setError(true))
      .finally(() => setLoading(false));
  };

  useEffect(load, []);

  if (loading) {
    return (
      <div>
        <PageHeader eyebrow="Command Overview" title="Dashboard" />
        <SkeletonStatCards count={4} />
        <div className="dash-charts">
          {[0, 1, 2].map((i) => (
            <div key={i} className="surface-card dash-panel">
              <SkeletonBlock width="50%" height={13} style={{ marginBottom: 16 }} />
              <SkeletonBlock height={190} />
            </div>
          ))}
        </div>
      </div>
    );
  }

  if (error) {
    return (
      <div>
        <PageHeader eyebrow="Command Overview" title="Dashboard" />
        <EmptyState isError title="Couldn't load dashboard data" description="The server may be unreachable, or your session may have expired." action={<RetryButton onClick={load} />} />
      </div>
    );
  }

  return (
    <div>
      <PageHeader eyebrow="Command Overview" title="Dashboard" />

      <div className="dash-grid">
        <StatCard icon={Folder} label="Total cases" value={data.total_cases} accent="var(--amber)" />
        <StatCard icon={ShieldAlert} label="Open / investigating" value={data.open_cases} accent="var(--red)" />
        <StatCard icon={CheckCircle2} label="Closure rate" value={`${data.closure_rate}%`} accent="var(--teal)" />
        <StatCard icon={Users} label="High-risk suspects" value={data.high_risk_suspects} accent="var(--amber)" />
      </div>

      <div className="dash-charts">
        <div className="surface-card dash-panel">
          <div className="dash-panel__title">Cases by crime type</div>
          <ResponsiveContainer width="100%" height={220}>
            <BarChart data={data.crime_by_type} margin={{ left: -20 }}>
              <XAxis dataKey="crime_type" tick={{ fill: 'var(--text-muted)', fontSize: 10 }} axisLine={{ stroke: 'var(--line)' }} tickLine={false} />
              <YAxis tick={{ fill: 'var(--text-muted)', fontSize: 10 }} axisLine={false} tickLine={false} />
              <Tooltip contentStyle={{ background: 'var(--surface)', border: '1px solid var(--line)', borderRadius: 8, fontSize: 12 }} labelStyle={{ color: 'var(--text-primary)' }} />
              <Bar dataKey="count" fill="var(--amber)" radius={[4, 4, 0, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </div>

        <div className="surface-card dash-panel">
          <div className="dash-panel__title">Top hotspot areas</div>
          <ResponsiveContainer width="100%" height={220}>
            <BarChart data={data.cases_by_area} layout="vertical" margin={{ left: 10 }}>
              <XAxis type="number" tick={{ fill: 'var(--text-muted)', fontSize: 10 }} axisLine={false} tickLine={false} />
              <YAxis dataKey="area" type="category" width={90} tick={{ fill: 'var(--text-muted)', fontSize: 10 }} axisLine={false} tickLine={false} />
              <Tooltip contentStyle={{ background: 'var(--surface)', border: '1px solid var(--line)', borderRadius: 8, fontSize: 12 }} labelStyle={{ color: 'var(--text-primary)' }} />
              <Bar dataKey="count" fill="var(--teal)" radius={[0, 4, 4, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </div>

        <div className="surface-card dash-panel">
          <div className="dash-panel__title">Status breakdown</div>
          <ResponsiveContainer width="100%" height={190}>
            <PieChart>
              <Pie data={data.cases_by_status} dataKey="count" nameKey="status" innerRadius={45} outerRadius={75} paddingAngle={3}>
                {data.cases_by_status.map((entry, i) => (
                  <Cell key={i} fill={STATUS_COLORS[entry.status] || '#888'} stroke="var(--surface)" strokeWidth={2} />
                ))}
              </Pie>
              <Tooltip contentStyle={{ background: 'var(--surface)', border: '1px solid var(--line)', borderRadius: 8, fontSize: 12 }} labelStyle={{ color: 'var(--text-primary)' }} />
            </PieChart>
          </ResponsiveContainer>
          <div className="dash-legend">
            {data.cases_by_status.map((entry) => (
              <div key={entry.status} className="dash-legend__item">
                <span className="dash-legend__dot" style={{ background: STATUS_COLORS[entry.status] || '#888' }} />
                <span>{entry.status.replace('_', ' ')}</span>
                <span className="mono dash-legend__count">{entry.count}</span>
              </div>
            ))}
          </div>
        </div>
      </div>

      <div className="surface-card dash-panel" style={{ marginTop: 20 }}>
        <div className="dash-panel__title">Recent cases</div>
        <div className="cases-table-scroll">
        <table className="dash-table">
          <thead>
            <tr><th>Case</th><th>Title</th><th>Area</th><th>Status</th><th>Suspect</th></tr>
          </thead>
          <tbody>
            {data.recent_cases.length === 0 ? (
              <tr><td colSpan={5} style={{ padding: 0 }}>
                <EmptyState title="No cases yet" description="File your first case to see it appear here." action={<Link to="/cases/new" className="btn btn-primary">File new case</Link>} />
              </td></tr>
            ) : data.recent_cases.map((c) => (
              <tr key={c.id} onClick={() => (window.location.href = `/cases/${c.id}`)}>
                <td className="mono">{c.case_number}</td>
                <td>{c.title}</td>
                <td>{c.area}</td>
                <td><span className="evidence-tag evidence-tag--neutral">{c.status.replace('_', ' ')}</span></td>
                <td>{c.confirmed_suspect__first_name ? `${c.confirmed_suspect__first_name} ${c.confirmed_suspect__last_name}` : <span style={{ color: 'var(--text-muted)' }}>Unidentified</span>}</td>
              </tr>
            ))}
          </tbody>
        </table>
        </div>
      </div>
    </div>
  );
}
