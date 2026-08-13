import { useEffect, useState, useRef } from 'react';
import { Link } from 'react-router-dom';
import { Search, MapPin, Users } from 'lucide-react';
import client from '../api/client';
import PageHeader from '../components/PageHeader';
import { SkeletonCardGrid } from '../components/Skeleton';
import EmptyState, { RetryButton } from '../components/EmptyState';
import './Suspects.css';

const RISK_VARIANT = { LOW: 'neutral', MEDIUM: 'amber', HIGH: 'red' };

export default function Suspects() {
  const [suspects, setSuspects] = useState(null);
  const [q, setQ] = useState('');
  const [debouncedQ, setDebouncedQ] = useState('');
  const [risk, setRisk] = useState('');
  const [error, setError] = useState(false);
  const debounceRef = useRef(null);

  useEffect(() => {
    clearTimeout(debounceRef.current);
    debounceRef.current = setTimeout(() => setDebouncedQ(q), 350);
    return () => clearTimeout(debounceRef.current);
  }, [q]);

  const load = () => {
    setError(false);
    const params = {};
    if (debouncedQ) params.search = debouncedQ;
    if (risk) params.risk_level = risk;
    client.get('/suspects/', { params })
      .then((r) => setSuspects(r.data))
      .catch(() => setError(true));
  };

  useEffect(load, [debouncedQ, risk]);

  const hasActiveFilters = q || risk;

  return (
    <div>
      <PageHeader eyebrow="Known Offenders" title="Suspect Database" />

      <div className="cases-filters">
        <div className="cases-search">
          <Search size={15} color="var(--text-muted)" />
          <input placeholder="Search name or code…" value={q} onChange={(e) => setQ(e.target.value)} aria-label="Search suspects" />
        </div>
        <select value={risk} onChange={(e) => setRisk(e.target.value)} className="cases-select" aria-label="Filter by risk level">
          <option value="">All risk levels</option>
          <option value="LOW">Low</option>
          <option value="MEDIUM">Medium</option>
          <option value="HIGH">High</option>
        </select>
      </div>

      {suspects === null && !error && <SkeletonCardGrid count={12} />}

      {error && (
        <EmptyState isError title="Couldn't load suspects" description="The server may be unreachable, or your session may have expired." action={<RetryButton onClick={load} />} />
      )}

      {suspects !== null && !error && suspects.length === 0 && (
        <EmptyState
          icon={Users}
          title={hasActiveFilters ? 'No suspects match your filters' : 'No suspects on file'}
          description={hasActiveFilters ? 'Try a different search term or clear your filters.' : 'Suspect records will appear here once added.'}
          action={hasActiveFilters && <button className="btn btn-ghost" onClick={() => { setQ(''); setRisk(''); }}>Clear filters</button>}
        />
      )}

      {suspects !== null && !error && suspects.length > 0 && (
        <div className="suspect-grid">
          {suspects.map((s) => (
            <Link to={`/suspects/${s.id}`} key={s.id} className="suspect-card surface-card">
              <div className="suspect-card__top">
                <strong>{s.full_name}</strong>
                <span className={`evidence-tag evidence-tag--${RISK_VARIANT[s.risk_level]}`}>{s.risk_level}</span>
              </div>
              <div className="mono suspect-card__code">{s.suspect_code}</div>
              <div className="suspect-card__meta">
                <span>{s.primary_crime_type.replace('_', ' ')}</span>
                <span><MapPin size={11} style={{ verticalAlign: -1, marginRight: 3 }} />{s.known_area}</span>
              </div>
            </Link>
          ))}
        </div>
      )}
    </div>
  );
}
