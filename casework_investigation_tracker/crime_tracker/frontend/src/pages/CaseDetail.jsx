import { useEffect, useState } from 'react';
import { useParams, Link, useNavigate } from 'react-router-dom';
import { Search, MapPin, Clock, Shield, History, ArrowLeft } from 'lucide-react';
import client from '../api/client';
import PageHeader from '../components/PageHeader';
import { SkeletonBlock } from '../components/Skeleton';
import EmptyState, { RetryButton } from '../components/EmptyState';
import './CaseDetail.css';

const ACTION_LABELS = {
  LOGIN: 'Logged in',
  CASE_CREATED: 'Case created',
  CASE_STATUS_CHANGED: 'Status changed',
  PREDICTION_RUN: 'Ran suspect prediction',
  SUSPECT_CONFIRMED: 'Confirmed suspect',
  SUSPECT_VIEWED: 'Viewed suspect record',
};

export default function CaseDetail() {
  const { id } = useParams();
  const navigate = useNavigate();
  const [c, setC] = useState(null);
  const [activity, setActivity] = useState([]);
  const [error, setError] = useState(null); // null | 'not_found' | 'error'

  const load = () => {
    setError(null);
    setC(null);
    client.get(`/cases/${id}/`)
      .then((r) => setC(r.data))
      .catch((e) => setError(e.response?.status === 404 ? 'not_found' : 'error'));
    client.get(`/cases/${id}/activity/`).then((r) => setActivity(r.data.activity)).catch(() => {});
  };

  useEffect(load, [id]);

  if (error === 'not_found') {
    return (
      <EmptyState
        isError title="Case not found"
        description={`No case exists with ID ${id}. It may have been removed, or the link may be incorrect.`}
        action={<Link to="/cases" className="btn btn-primary">Back to cases</Link>}
      />
    );
  }

  if (error === 'error') {
    return <EmptyState isError title="Couldn't load this case" description="The server may be unreachable, or your session may have expired." action={<RetryButton onClick={load} />} />;
  }

  if (!c) {
    return (
      <div>
        <SkeletonBlock width={140} height={11} style={{ marginBottom: 10 }} />
        <SkeletonBlock width={320} height={26} style={{ marginBottom: 28 }} />
        <div className="case-detail-grid">
          <div className="surface-card case-panel"><SkeletonBlock height={180} /></div>
          <div className="surface-card case-panel"><SkeletonBlock height={180} /></div>
        </div>
      </div>
    );
  }

  return (
    <div>
      <button className="back-link" onClick={() => navigate('/cases')}>
        <ArrowLeft size={13} /> Back to cases
      </button>

      <PageHeader
        eyebrow={c.case_number}
        title={c.title}
        action={
          !c.confirmed_suspect && (
            <Link to={`/investigate?case_id=${c.id}`} className="btn btn-primary">
              <Search size={16} /> Investigate this case
            </Link>
          )
        }
      />

      <div className="case-detail-grid">
        <div className="surface-card case-panel">
          <div className="case-panel__title">Case attributes</div>
          <div className="case-facts">
            <div className="case-fact"><span>Crime type</span><strong>{c.crime_type.replace('_', ' ')}</strong></div>
            <div className="case-fact"><span>Location type</span><strong>{c.location_type.replace('_', ' ')}</strong></div>
            <div className="case-fact"><span>Area</span><strong><MapPin size={12} style={{ marginRight: 4, verticalAlign: -1 }} />{c.area}</strong></div>
            <div className="case-fact"><span>Time of day</span><strong><Clock size={12} style={{ marginRight: 4, verticalAlign: -1 }} />{c.time_of_day}</strong></div>
            <div className="case-fact"><span>Day</span><strong>{c.day_of_week}</strong></div>
            <div className="case-fact"><span>Weapon</span><strong>{c.weapon_used.replace('_', ' ')}</strong></div>
            <div className="case-fact"><span>Occurred</span><strong className="mono">{c.date_occurred}</strong></div>
            <div className="case-fact"><span>Reported</span><strong className="mono">{c.date_reported}</strong></div>
            <div className="case-fact"><span>Officer</span><strong>{c.assigned_officer || '—'}</strong></div>
          </div>
          {c.description && <p className="case-desc">{c.description}</p>}
        </div>

        <div className="surface-card case-panel">
          <div className="case-panel__title">Confirmed suspect</div>
          {c.confirmed_suspect ? (
            <Link to={`/suspects/${c.confirmed_suspect.id}`} className="case-suspect-link">
              <Shield size={16} color="var(--amber)" />
              <div>
                <div style={{ fontWeight: 600 }}>{c.confirmed_suspect.full_name}</div>
                <div className="mono" style={{ fontSize: 12, color: 'var(--text-muted)' }}>{c.confirmed_suspect.suspect_code}</div>
              </div>
            </Link>
          ) : (
            <p style={{ color: 'var(--text-muted)', fontSize: 13.5 }}>No suspect confirmed yet. Run the Investigate wizard to get ranked, evidence-matched suggestions.</p>
          )}
        </div>
      </div>

      <div className="case-detail-grid" style={{ marginTop: 14 }}>
        <div className="surface-card case-panel">
          <div className="case-panel__title">Evidence ({c.evidence_items.length})</div>
          {c.evidence_items.length === 0 && <p className="case-empty">No evidence logged yet.</p>}
          {c.evidence_items.map((e) => (
            <div key={e.id} className="case-list-item">
              <span className="evidence-tag evidence-tag--teal">{e.evidence_type.replace('_', ' ')}</span>
              <p>{e.description}</p>
            </div>
          ))}
        </div>

        <div className="surface-card case-panel">
          <div className="case-panel__title">Witnesses ({c.witnesses.length})</div>
          {c.witnesses.length === 0 && <p className="case-empty">No witnesses logged yet.</p>}
          {c.witnesses.map((w) => (
            <div key={w.id} className="case-list-item">
              <strong>{w.name}</strong>
              <p>{w.statement || 'No statement recorded'}</p>
            </div>
          ))}
        </div>
      </div>

      <div className="surface-card case-panel" style={{ marginTop: 14 }}>
        <div className="case-panel__title"><History size={13} style={{ verticalAlign: -2, marginRight: 6 }} />Activity log</div>
        {activity.length === 0 && <p className="case-empty">No activity recorded yet.</p>}
        <div className="case-activity-list">
          {activity.map((entry, i) => (
            <div key={i} className="case-activity-item">
              <div className="case-activity-item__dot" />
              <div className="case-activity-item__body">
                {entry.type === 'confirmation' ? (
                  <>
                    <div className="case-activity-item__title">
                      <strong>{entry.data.confirmed_by_username}</strong> confirmed <strong>{entry.data.suspect_name}</strong> ({entry.data.suspect_code})
                    </div>
                    <div className="case-activity-item__justification">"{entry.data.justification}"</div>
                  </>
                ) : (
                  <div className="case-activity-item__title">
                    <strong>{entry.data.actor_username || 'System'}</strong> {ACTION_LABELS[entry.data.action] || entry.data.action}
                  </div>
                )}
                <div className="mono case-activity-item__time">{new Date(entry.timestamp).toLocaleString()}</div>
              </div>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
