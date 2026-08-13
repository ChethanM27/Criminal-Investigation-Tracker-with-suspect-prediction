import { useState } from 'react';
import { useNavigate, Link } from 'react-router-dom';
import { ArrowLeft } from 'lucide-react';
import client from '../api/client';
import PageHeader from '../components/PageHeader';
import { useToast } from '../context/ToastContext';
import './CaseNew.css';

const CRIME_TYPES = ['THEFT', 'BURGLARY', 'ASSAULT', 'ROBBERY', 'FRAUD', 'DRUG_OFFENSE', 'CYBERCRIME', 'HOMICIDE', 'VANDALISM'];
const LOCATION_TYPES = ['RESIDENTIAL', 'COMMERCIAL', 'STREET', 'ONLINE', 'INDUSTRIAL'];
const TIME_OF_DAY = ['MORNING', 'AFTERNOON', 'EVENING', 'NIGHT'];
const DAYS = ['MON', 'TUE', 'WED', 'THU', 'FRI', 'SAT', 'SUN'];
const WEAPONS = ['NONE', 'KNIFE', 'FIREARM', 'BLUNT_OBJECT', 'OTHER'];

const FIELD_LABELS = {
  case_number: 'Case number', title: 'Title', area: 'Area',
  date_occurred: 'Date occurred', date_reported: 'Date reported',
};

const initial = {
  case_number: '', title: '', description: '', crime_type: 'THEFT', location_type: 'STREET',
  area: '', time_of_day: 'EVENING', day_of_week: 'MON', weapon_used: 'NONE',
  date_reported: '', date_occurred: '', status: 'OPEN', assigned_officer: '',
};

export default function CaseNew() {
  const [form, setForm] = useState(initial);
  const [saving, setSaving] = useState(false);
  const [errors, setErrors] = useState({});
  const navigate = useNavigate();
  const { notify } = useToast();

  const set = (k) => (e) => setForm({ ...form, [k]: e.target.value });
  const fieldError = (k) => errors[k]?.[0];

  const handleSubmit = async (e) => {
    e.preventDefault();
    setSaving(true);
    setErrors({});
    try {
      const resp = await client.post('/cases/', form);
      notify(`Case ${resp.data.case_number} filed successfully.`, 'success');
      navigate(`/cases/${resp.data.id}`);
    } catch (err) {
      const data = err.response?.data;
      if (data && typeof data === 'object') {
        setErrors(data);
        notify('Please fix the highlighted fields.', 'error');
      } else {
        notify('Could not save the case. Please try again.', 'error');
      }
    } finally {
      setSaving(false);
    }
  };

  return (
    <div>
      <button className="back-link" onClick={() => navigate('/cases')}>
        <ArrowLeft size={13} /> Back to cases
      </button>
      <PageHeader eyebrow="New Entry" title="File New Case" />
      <form onSubmit={handleSubmit} className="surface-card case-form" noValidate>
        <div className="case-form__row">
          <label>
            Case number
            <input value={form.case_number} onChange={set('case_number')} placeholder="CASE-2026-00001" className={fieldError('case_number') ? 'has-error' : ''} required />
            {fieldError('case_number') && <span className="field-error">{fieldError('case_number')}</span>}
          </label>
          <label>
            Title
            <input value={form.title} onChange={set('title')} className={fieldError('title') ? 'has-error' : ''} required />
            {fieldError('title') && <span className="field-error">{fieldError('title')}</span>}
          </label>
        </div>
        <label className="case-form__full">Description<textarea rows={3} value={form.description} onChange={set('description')} /></label>
        <div className="case-form__row">
          <label>Crime type<select value={form.crime_type} onChange={set('crime_type')}>{CRIME_TYPES.map(v => <option key={v} value={v}>{v.replace('_',' ')}</option>)}</select></label>
          <label>Location type<select value={form.location_type} onChange={set('location_type')}>{LOCATION_TYPES.map(v => <option key={v} value={v}>{v}</option>)}</select></label>
        </div>
        <div className="case-form__row">
          <label>
            Area
            <input value={form.area} onChange={set('area')} className={fieldError('area') ? 'has-error' : ''} required />
            {fieldError('area') && <span className="field-error">{fieldError('area')}</span>}
          </label>
          <label>Weapon used<select value={form.weapon_used} onChange={set('weapon_used')}>{WEAPONS.map(v => <option key={v} value={v}>{v.replace('_',' ')}</option>)}</select></label>
        </div>
        <div className="case-form__row">
          <label>Time of day<select value={form.time_of_day} onChange={set('time_of_day')}>{TIME_OF_DAY.map(v => <option key={v} value={v}>{v}</option>)}</select></label>
          <label>Day of week<select value={form.day_of_week} onChange={set('day_of_week')}>{DAYS.map(v => <option key={v} value={v}>{v}</option>)}</select></label>
        </div>
        <div className="case-form__row">
          <label>
            Date occurred
            <input type="date" value={form.date_occurred} onChange={set('date_occurred')} className={fieldError('date_occurred') ? 'has-error' : ''} required />
            {fieldError('date_occurred') && <span className="field-error">{fieldError('date_occurred')}</span>}
          </label>
          <label>
            Date reported
            <input type="date" value={form.date_reported} onChange={set('date_reported')} className={fieldError('date_reported') ? 'has-error' : ''} required />
            {fieldError('date_reported') && <span className="field-error">{fieldError('date_reported')}</span>}
          </label>
        </div>
        <label className="case-form__full">Assigned officer<input value={form.assigned_officer} onChange={set('assigned_officer')} /></label>

        <div className="case-form__actions">
          <Link to="/cases" className="btn btn-ghost">Cancel</Link>
          <button className="btn btn-primary" type="submit" disabled={saving}>
            {saving ? 'Saving…' : 'Save case'}
          </button>
        </div>
      </form>
    </div>
  );
}
