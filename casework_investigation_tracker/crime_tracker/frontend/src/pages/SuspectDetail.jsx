import { useEffect, useState } from 'react';
import { useParams, Link, useNavigate } from 'react-router-dom';
import { ArrowLeft } from 'lucide-react';
import client from '../api/client';
import PageHeader from '../components/PageHeader';
import { SkeletonBlock } from '../components/Skeleton';
import EmptyState, { RetryButton } from '../components/EmptyState';
import './CaseDetail.css';

const RISK_VARIANT = { LOW: 'neutral', MEDIUM: 'amber', HIGH: 'red' };

export default function SuspectDetail() {
  const { id } = useParams();
  const navigate = useNavigate();
  const [s, setS] = useState(null);
  const [error, setError] = useState(null);

  const load = () => {
    setError(null);
    setS(null);
    client.get(`/suspects/${id}/`)
      .then((r) => setS(r.data))
      .catch((e) => setError(e.response?.status === 404 ? 'not_found' : 'error'));
  };

  useEffect(load, [id]);

  if (error === 'not_found') {
    return (
      <EmptyState
        isError title="Suspect not found"
        description={`No suspect record exists with ID ${id}.`}
        action={<Link to="/suspects" className="btn btn-primary">Back to suspects</Link>}
      />
    );
  }

  if (error === 'error') {
    return <EmptyState isError title="Couldn't load this profile" description="The server may be unreachable, or your session may have expired." action={<RetryButton onClick={load} />} />;
  }

  if (!s) {
    return (
      <div>
        <SkeletonBlock width={100} height={11} style={{ marginBottom: 10 }} />
        <SkeletonBlock width={220} height={26} style={{ marginBottom: 28 }} />
        <div className="case-detail-grid">
          <div className="surface-card case-panel"><SkeletonBlock height={220} /></div>
          <div className="surface-card case-panel"><SkeletonBlock height={80} /></div>
        </div>
      </div>
    );
  }

  return (
    <div>
      <button className="back-link" onClick={() => navigate('/suspects')}>
        <ArrowLeft size={13} /> Back to suspects
      </button>

      <PageHeader
        eyebrow={s.suspect_code}
        title={s.full_name}
        action={<span className={`evidence-tag evidence-tag--${RISK_VARIANT[s.risk_level]}`} style={{ fontSize: 12, padding: '5px 12px' }}>{s.risk_level} risk</span>}
      />

      <div className="case-detail-grid">
        <div className="surface-card case-panel">
          <div className="case-panel__title">Profile</div>
          <div className="case-facts">
            <div className="case-fact"><span>Age</span><strong>{s.age}</strong></div>
            <div className="case-fact"><span>Gender</span><strong>{s.gender}</strong></div>
            <div className="case-fact"><span>Known area</span><strong>{s.known_area}</strong></div>
            <div className="case-fact"><span>Primary crime</span><strong>{s.primary_crime_type.replace('_', ' ')}</strong></div>
            <div className="case-fact"><span>Height</span><strong>{s.height_cm} cm</strong></div>
            <div className="case-fact"><span>Build</span><strong>{s.build}</strong></div>
            <div className="case-fact"><span>Hair color</span><strong>{s.hair_color}</strong></div>
            <div className="case-fact"><span>Vehicle</span><strong>{s.vehicle_type}</strong></div>
            <div className="case-fact"><span>Prior convictions</span><strong>{s.prior_convictions}</strong></div>
            <div className="case-fact"><span>Distinguishing marks</span><strong>{s.has_tattoo_or_scar ? (s.distinguishing_marks || 'Yes') : 'None reported'}</strong></div>
          </div>
        </div>

        <div className="surface-card case-panel">
          <div className="case-panel__title">Investigative notes</div>
          <p style={{ fontSize: 13.5, color: 'var(--text-secondary)', lineHeight: 1.6 }}>{s.notes || 'No notes recorded.'}</p>
        </div>
      </div>
    </div>
  );
}
