import { useEffect, useState, useCallback, useRef } from 'react';
import { useSearchParams, Link } from 'react-router-dom';
import { motion, AnimatePresence } from 'framer-motion';
import { ChevronLeft, RotateCcw, CheckCircle2, FileSearch, ShieldAlert, Lock } from 'lucide-react';
import client from '../api/client';
import PageHeader from '../components/PageHeader';
import { useAuth } from '../context/AuthContext';
import { useToast } from '../context/ToastContext';
import './Wizard.css';

export default function Wizard() {
  const [searchParams] = useSearchParams();
  const caseId = searchParams.get('case_id');
  const { canConfirmSuspects } = useAuth();
  const { notify } = useToast();

  const [questions, setQuestions] = useState([]);
  const [step, setStep] = useState(0);
  const [answers, setAnswers] = useState({});
  const [results, setResults] = useState([]);
  const [narrowing, setNarrowing] = useState(false);
  const [confirmed, setConfirmed] = useState(false);
  const [confirmTarget, setConfirmTarget] = useState(null); // suspect being confirmed (opens justification panel)
  const [justification, setJustification] = useState('');
  const [confirmError, setConfirmError] = useState(null);
  const [confirming, setConfirming] = useState(false);
  const debounceRef = useRef(null);

  useEffect(() => {
    client.get('/wizard/questions/').then((r) => setQuestions(r.data.questions));
  }, []);

  const runNarrow = useCallback((nextAnswers) => {
    if (Object.keys(nextAnswers).length === 0) {
      setResults([]);
      return;
    }
    setNarrowing(true);
    client.post('/wizard/narrow/', { answers: nextAnswers, case_id: caseId ? Number(caseId) : null })
      .then((r) => setResults(r.data.results))
      .catch(() => setResults([]))
      .finally(() => setNarrowing(false));
  }, [caseId]);

  const answerQuestion = (questionId, value) => {
    const next = { ...answers, [questionId]: value };
    setAnswers(next);
    runNarrow(next);
    if (step < questions.length - 1) {
      setTimeout(() => setStep((s) => s + 1), 220);
    }
  };

  const skip = () => {
    if (step < questions.length - 1) setStep((s) => s + 1);
  };

  const goBack = () => {
    if (step > 0) setStep((s) => s - 1);
  };

  const jumpTo = (index) => {
    setStep(index);
  };

  const clearAnswer = (questionId, e) => {
    e.stopPropagation();
    const next = { ...answers };
    delete next[questionId];
    setAnswers(next);
    runNarrow(next);
  };

  const reset = () => {
    if (answeredCount > 0 && !window.confirm(`Discard ${answeredCount} answered clue${answeredCount === 1 ? '' : 's'} and start over?`)) {
      return;
    }
    setAnswers({});
    setResults([]);
    setStep(0);
    setConfirmed(false);
  };

  const confirmSuspect = async (suspectId) => {
    if (!caseId) return;
    setConfirming(true);
    setConfirmError(null);
    try {
      await client.post('/wizard/confirm/', {
        case_id: Number(caseId), suspect_id: suspectId, answers, justification,
      });
      setConfirmed(true);
      notify('Suspect confirmed and case closed.', 'success');
    } catch (e) {
      const detail = e.response?.data?.detail || e.response?.data?.justification?.[0] || 'Could not confirm suspect.';
      setConfirmError(detail);
      notify(detail, 'error');
    } finally {
      setConfirming(false);
    }
  };

  const currentQuestion = questions[step];
  const answeredCount = Object.keys(answers).length;

  if (confirmed) {
    return (
      <div className="wizard-confirmed">
        <CheckCircle2 size={40} color="var(--teal)" />
        <h2>Suspect confirmed</h2>
        <p>The case has been updated and marked closed.</p>
        <Link to={`/cases/${caseId}`} className="btn btn-primary" style={{ marginTop: 18 }}>Back to case file</Link>
      </div>
    );
  }

  return (
    <div>
      <PageHeader
        eyebrow={caseId ? `Investigating case #${caseId}` : 'Freeform Investigation'}
        title="Investigate"
        action={
          <button className="btn btn-ghost" onClick={reset}>
            <RotateCcw size={14} /> Reset
          </button>
        }
      />

      {questions.length > 0 && (
        <div className="wizard-progress">
          <div className="wizard-progress__bar">
            <div className="wizard-progress__fill" style={{ width: `${((step + 1) / questions.length) * 100}%` }} />
          </div>
          <span className="mono wizard-progress__label">Step {step + 1} of {questions.length} · {answeredCount} clues logged</span>
        </div>
      )}

      {answeredCount > 0 && (
        <div className="wizard-chips">
          {questions.map((q, i) => {
            const val = answers[q.id];
            if (val === undefined) return null;
            const label = q.options.find((o) => o.value === val)?.label || val;
            return (
              <button key={q.id} className={`wizard-chip${i === step ? ' wizard-chip--active' : ''}`} onClick={() => jumpTo(i)}>
                <span className="wizard-chip__q">{q.short}:</span> {label}
                <span className="wizard-chip__clear" onClick={(e) => clearAnswer(q.id, e)}>×</span>
              </button>
            );
          })}
        </div>
      )}

      <div className="wizard-grid">
        <div className="wizard-question-col">
          <AnimatePresence mode="wait">
            {currentQuestion && (
              <motion.div
                key={currentQuestion.id}
                initial={{ opacity: 0, x: 24 }}
                animate={{ opacity: 1, x: 0 }}
                exit={{ opacity: 0, x: -24 }}
                transition={{ duration: 0.22, ease: 'easeOut' }}
                className="paper-card wizard-question"
              >
                <div className="eyebrow" style={{ color: 'var(--amber-dim)' }}>
                  {currentQuestion.group === 'case' ? 'Crime context' : 'Physical description'}
                </div>
                <h2 className="wizard-question__text">{currentQuestion.text}</h2>

                <div className="wizard-options">
                  {currentQuestion.options.map((opt) => (
                    <button
                      key={opt.value}
                      className={`wizard-option${answers[currentQuestion.id] === opt.value ? ' wizard-option--selected' : ''}`}
                      onClick={() => answerQuestion(currentQuestion.id, opt.value)}
                    >
                      {opt.label}
                    </button>
                  ))}
                </div>

                <div className="wizard-question__nav">
                  <button className="wizard-nav-btn" onClick={goBack} disabled={step === 0}>
                    <ChevronLeft size={15} /> Back
                  </button>
                  <button className="wizard-nav-btn" onClick={skip} disabled={step === questions.length - 1}>
                    Skip this clue
                  </button>
                </div>
              </motion.div>
            )}
          </AnimatePresence>
        </div>

        <div className="wizard-results-col">
          <div className="surface-card wizard-results">
            <div className="wizard-results__header">
              <FileSearch size={15} color="var(--amber)" />
              <span>Ranked suspects</span>
              {narrowing && <span className="mono wizard-results__updating">updating…</span>}
            </div>

            {results.length === 0 && (
              <p className="wizard-results__empty">Answer a clue to begin narrowing the suspect pool.</p>
            )}

            <div className="wizard-results__list">
              <AnimatePresence>
                {results.map((r, idx) => (
                  <motion.div
                    layout
                    key={r.suspect.id}
                    initial={{ opacity: 0, y: 8 }}
                    animate={{ opacity: 1, y: 0 }}
                    exit={{ opacity: 0 }}
                    transition={{ duration: 0.25 }}
                    className="wizard-result-card"
                  >
                    <div className="wizard-result-card__top">
                      <div className="wizard-result-card__rank mono">#{idx + 1}</div>
                      <div style={{ flex: 1 }}>
                        <Link to={`/suspects/${r.suspect.id}`} className="wizard-result-card__name">{r.suspect.full_name}</Link>
                        <div className="mono wizard-result-card__code">{r.suspect.suspect_code} · {r.suspect.known_area}</div>
                      </div>
                      <div style={{ textAlign: 'right' }}>
                        <div className="wizard-result-card__score mono">{r.score}%</div>
                        {r.match_fraction && <div className="mono wizard-result-card__fraction">{r.match_fraction} clues</div>}
                      </div>
                    </div>

                    <div className="wizard-confidence-bar">
                      <motion.div
                        className="wizard-confidence-fill"
                        animate={{ width: `${r.score}%` }}
                        transition={{ duration: 0.3 }}
                      />
                    </div>

                    {r.matched_clues.length > 0 && (
                      <div className="wizard-result-card__tags">
                        {r.matched_clues.map((m, i) => (
                          <span key={i} className="evidence-tag evidence-tag--teal">{m}</span>
                        ))}
                      </div>
                    )}

                    {caseId && (
                      canConfirmSuspects ? (
                        <button className="btn btn-ghost wizard-confirm-btn" onClick={() => { setConfirmTarget(r.suspect); setJustification(''); setConfirmError(null); }}>
                          Confirm as suspect
                        </button>
                      ) : (
                        <div className="wizard-locked-notice">
                          <Lock size={12} /> Supervisor sign-off required to confirm
                        </div>
                      )
                    )}
                  </motion.div>
                ))}
              </AnimatePresence>
            </div>
          </div>
        </div>
      </div>

      <AnimatePresence>
        {confirmTarget && (
          <div className="wizard-modal-backdrop" onClick={() => !confirming && setConfirmTarget(null)}>
            <motion.div
              className="paper-card wizard-modal"
              initial={{ opacity: 0, scale: 0.96, y: 8 }}
              animate={{ opacity: 1, scale: 1, y: 0 }}
              exit={{ opacity: 0, scale: 0.96 }}
              onClick={(e) => e.stopPropagation()}
            >
              <div className="eyebrow" style={{ color: 'var(--amber-dim)', display: 'flex', alignItems: 'center', gap: 6 }}>
                <ShieldAlert size={13} /> Supervisor confirmation required
              </div>
              <h2 className="wizard-modal__title">Confirm {confirmTarget.full_name} as suspect?</h2>
              <p className="wizard-modal__note">
                This closes the case and creates a permanent, attributable record.
                State your reasoning — this is not a formality, it becomes part of the
                case's audit trail.
              </p>
              <textarea
                className="wizard-modal__textarea"
                rows={4}
                placeholder="e.g. Physical description, known area, and prior MO for burglary all match. Corroborated by witness statement logged on the case file."
                value={justification}
                onChange={(e) => setJustification(e.target.value)}
                autoFocus
              />
              <div className="mono" style={{ fontSize: 11, color: justification.length < 20 ? 'var(--red)' : 'var(--teal-dim)', marginTop: 4 }}>
                {justification.length}/20 characters minimum
              </div>
              {confirmError && <div className="wizard-modal__error">{confirmError}</div>}
              <div className="wizard-modal__actions">
                <button className="wizard-nav-btn" onClick={() => setConfirmTarget(null)} disabled={confirming}>Cancel</button>
                <button
                  className="btn btn-paper"
                  disabled={justification.trim().length < 20 || confirming}
                  onClick={() => confirmSuspect(confirmTarget.id)}
                >
                  {confirming ? 'Confirming…' : 'Confirm & close case'}
                </button>
              </div>
            </motion.div>
          </div>
        )}
      </AnimatePresence>
    </div>
  );
}
