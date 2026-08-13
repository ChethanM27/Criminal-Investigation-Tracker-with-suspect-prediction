import { useEffect, useState, useRef } from 'react';
import { Link } from 'react-router-dom';
import { Plus, Search, FolderOpen } from 'lucide-react';
import client from '../api/client';
import PageHeader from '../components/PageHeader';
import { SkeletonTable } from '../components/Skeleton';
import EmptyState, { RetryButton } from '../components/EmptyState';
import './Cases.css';

const STATUS_VARIANT = { OPEN: 'amber', UNDER_INVESTIGATION: 'teal', CLOSED: 'neutral', COLD: 'neutral' };

export default function Cases() {
  const [cases, setCases] = useState(null);
  const [q, setQ] = useState('');
  const [debouncedQ, setDebouncedQ] = useState('');
  const [status, setStatus] = useState('');
  const [error, setError] = useState(false);
  const debounceRef = useRef(null);

  // Debounce free-text search so we're not firing a request on every keystroke
  useEffect(() => {
    clearTimeout(debounceRef.current);
    debounceRef.current = setTimeout(() => setDebouncedQ(q), 350);
    return () => clearTimeout(debounceRef.current);
  }, [q]);

  const load = () => {
    setError(false);
    const params = {};
    if (debouncedQ) params.search = debouncedQ;
    if (status) params.status = status;
    client.get('/cases/', { params })
      .then((r) => setCases(r.data))
      .catch(() => setError(true));
  };

  useEffect(load, [debouncedQ, status]);

  const hasActiveFilters = q || status;
  const clearFilters = () => { setQ(''); setStatus(''); };

  return (
    <div>
      <PageHeader
        eyebrow="Case Files"
        title="Cases"
        action={
          <Link to="/cases/new" className="btn btn-primary">
            <Plus size={16} /> File new case
          </Link>
        }
      />

      <div className="cases-filters">
        <div className="cases-search">
          <Search size={15} color="var(--text-muted)" />
          <input placeholder="Search case #, title, area…" value={q} onChange={(e) => setQ(e.target.value)} aria-label="Search cases" />
        </div>
        <select value={status} onChange={(e) => setStatus(e.target.value)} className="cases-select" aria-label="Filter by status">
          <option value="">All statuses</option>
          <option value="OPEN">Open</option>
          <option value="UNDER_INVESTIGATION">Under investigation</option>
          <option value="CLOSED">Closed</option>
          <option value="COLD">Cold case</option>
        </select>
      </div>

      {cases === null && !error && <SkeletonTable rows={8} cols={7} />}

      {error && (
        <EmptyState isError title="Couldn't load cases" description="The server may be unreachable, or your session may have expired." action={<RetryButton onClick={load} />} />
      )}

      {cases !== null && !error && cases.length === 0 && (
        <EmptyState
          icon={FolderOpen}
          title={hasActiveFilters ? 'No cases match your filters' : 'No cases yet'}
          description={hasActiveFilters ? 'Try a different search term or clear your filters.' : 'File your first case to start tracking an investigation.'}
          action={hasActiveFilters
            ? <button className="btn btn-ghost" onClick={clearFilters}>Clear filters</button>
            : <Link to="/cases/new" className="btn btn-primary">File new case</Link>}
        />
      )}

      {cases !== null && !error && cases.length > 0 && (
        <div className="surface-card">
          <div className="cases-table-scroll">
          <table className="cases-table">
            <thead>
              <tr>
                <th>Case #</th><th>Title</th><th>Type</th><th>Area</th><th>Reported</th><th>Status</th><th>Suspect</th>
              </tr>
            </thead>
            <tbody>
              {cases.map((c) => (
                <tr key={c.id} onClick={() => (window.location.href = `/cases/${c.id}`)}>
                  <td className="mono">{c.case_number}</td>
                  <td>{c.title}</td>
                  <td>{c.crime_type.replace('_', ' ')}</td>
                  <td>{c.area}</td>
                  <td className="mono" style={{ fontSize: 12 }}>{c.date_reported}</td>
                  <td><span className={`evidence-tag evidence-tag--${STATUS_VARIANT[c.status]}`}>{c.status.replace('_', ' ')}</span></td>
                  <td>{c.confirmed_suspect ? c.confirmed_suspect.full_name : <span style={{ color: 'var(--text-muted)' }}>Unidentified</span>}</td>
                </tr>
              ))}
            </tbody>
          </table>
          </div>
        </div>
      )}
    </div>
  );
}
