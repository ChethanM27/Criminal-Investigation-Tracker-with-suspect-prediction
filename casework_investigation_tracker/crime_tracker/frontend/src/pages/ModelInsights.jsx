import { useEffect, useState } from 'react';
import { BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer, Cell, ErrorBar } from 'recharts';
import { BrainCircuit, AlertTriangle } from 'lucide-react';
import client from '../api/client';
import PageHeader from '../components/PageHeader';
import './ModelInsights.css';

const MODEL_LABELS = {
  random_forest: 'Random Forest',
  logistic_regression: 'Logistic Regression',
  k_nearest_neighbors: 'k-Nearest Neighbors',
};

const MODEL_COLORS = {
  random_forest: 'var(--amber)',
  logistic_regression: 'var(--teal)',
  k_nearest_neighbors: 'var(--text-muted)',
};

export default function ModelInsights() {
  const [report, setReport] = useState(null);
  const [error, setError] = useState(null);

  useEffect(() => {
    client.get('/ml/evaluation/')
      .then((r) => setReport(r.data))
      .catch((e) => setError(e.response?.data?.detail || 'Could not load evaluation report.'));
  }, []);

  if (error) {
    return (
      <div>
        <PageHeader eyebrow="Model Insights" title="Evaluation Report" />
        <div className="surface-card" style={{ padding: 24, display: 'flex', gap: 12, alignItems: 'center' }}>
          <AlertTriangle size={18} color="var(--amber)" />
          <span style={{ color: 'var(--text-secondary)', fontSize: 13.5 }}>{error}</span>
        </div>
      </div>
    );
  }

  if (!report) return <div className="eyebrow">Loading evaluation report…</div>;

  const baselineData = Object.entries(report.baseline_comparison).map(([key, val]) => ({
    name: MODEL_LABELS[key] || key,
    key,
    accuracy: val.cv_mean_accuracy * 100,
    std: val.cv_std_accuracy * 100,
  }));

  const featureData = report.feature_importance.map((f) => ({
    name: f.feature.replace('_', ' '),
    importance: f.importance * 100,
  }));

  return (
    <div>
      <PageHeader eyebrow="Model Insights" title="Evaluation Report" />

      <div className="mi-grid">
        <div className="surface-card mi-stat">
          <div className="mi-stat__label">Held-out accuracy</div>
          <div className="mi-stat__value">{(report.production_model.held_out_accuracy * 100).toFixed(1)}%</div>
        </div>
        <div className="surface-card mi-stat">
          <div className="mi-stat__label">Top-3 accuracy</div>
          <div className="mi-stat__value">{(report.production_model.held_out_top3_accuracy * 100).toFixed(1)}%</div>
        </div>
        <div className="surface-card mi-stat">
          <div className="mi-stat__label">Suspect classes</div>
          <div className="mi-stat__value">{report.dataset.n_suspect_classes}</div>
        </div>
        <div className="surface-card mi-stat">
          <div className="mi-stat__label">Training cases</div>
          <div className="mi-stat__value">{report.dataset.n_train}</div>
        </div>
      </div>

      <div className="mi-two-col">
        <div className="surface-card mi-panel">
          <div className="mi-panel__title">
            <BrainCircuit size={15} color="var(--amber)" />
            Baseline model comparison (5-fold cross-validation)
          </div>
          <p className="mi-panel__note">
            Mean accuracy across 5 stratified folds. Error bars show ±1 standard deviation —
            overlapping bars mean the models are not meaningfully different.
          </p>
          <ResponsiveContainer width="100%" height={220}>
            <BarChart data={baselineData} margin={{ left: -10 }}>
              <XAxis dataKey="name" tick={{ fill: 'var(--text-muted)', fontSize: 11 }} axisLine={{ stroke: 'var(--line)' }} tickLine={false} />
              <YAxis tick={{ fill: 'var(--text-muted)', fontSize: 10 }} axisLine={false} tickLine={false} unit="%" />
              <Tooltip
                contentStyle={{ background: 'var(--surface)', border: '1px solid var(--line)', borderRadius: 8, fontSize: 12 }}
                labelStyle={{ color: 'var(--text-primary)' }}
                formatter={(v) => `${v.toFixed(1)}%`}
              />
              <Bar dataKey="accuracy" radius={[4, 4, 0, 0]}>
                {baselineData.map((d, i) => <Cell key={i} fill={MODEL_COLORS[d.key]} />)}
                <ErrorBar dataKey="std" width={4} strokeWidth={1.5} stroke="var(--text-secondary)" />
              </Bar>
            </BarChart>
          </ResponsiveContainer>
          <div className="mi-model-table">
            {baselineData.map((d) => (
              <div key={d.key} className="mi-model-row">
                <span className="mi-model-dot" style={{ background: MODEL_COLORS[d.key] }} />
                <span>{d.name}</span>
                <span className="mono">{d.accuracy.toFixed(1)}% ± {d.std.toFixed(1)}%</span>
              </div>
            ))}
          </div>
        </div>

        <div className="surface-card mi-panel">
          <div className="mi-panel__title">
            <BrainCircuit size={15} color="var(--teal)" />
            Feature importance
          </div>
          <p className="mi-panel__note">
            Which case attributes the production model actually relies on, aggregated
            from one-hot encoded columns back to their original features.
          </p>
          <ResponsiveContainer width="100%" height={260}>
            <BarChart data={featureData} layout="vertical" margin={{ left: 10 }}>
              <XAxis type="number" tick={{ fill: 'var(--text-muted)', fontSize: 10 }} axisLine={false} tickLine={false} unit="%" />
              <YAxis dataKey="name" type="category" width={90} tick={{ fill: 'var(--text-muted)', fontSize: 11 }} axisLine={false} tickLine={false} />
              <Tooltip
                contentStyle={{ background: 'var(--surface)', border: '1px solid var(--line)', borderRadius: 8, fontSize: 12 }}
                labelStyle={{ color: 'var(--text-primary)' }}
                formatter={(v) => `${v.toFixed(1)}%`}
              />
              <Bar dataKey="importance" fill="var(--teal)" radius={[0, 4, 4, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </div>
      </div>

      <div className="surface-card mi-panel" style={{ marginTop: 14 }}>
        <div className="mi-panel__title">Per-class performance (held-out test set)</div>
        <div className="mi-metrics-row">
          <div><span>Macro-avg precision</span><strong>{report.production_model.macro_avg_precision.toFixed(3)}</strong></div>
          <div><span>Macro-avg recall</span><strong>{report.production_model.macro_avg_recall.toFixed(3)}</strong></div>
          <div><span>Macro-avg F1</span><strong>{report.production_model.macro_avg_f1.toFixed(3)}</strong></div>
          <div><span>Weighted-avg F1</span><strong>{report.production_model.weighted_avg_f1.toFixed(3)}</strong></div>
        </div>
      </div>

      {report.top_confusions.length > 0 && (
        <div className="surface-card mi-panel" style={{ marginTop: 14 }}>
          <div className="mi-panel__title">Most confused suspect pairs</div>
          <p className="mi-panel__note">
            Where the model's top prediction was wrong, these pairs were mistaken for each
            other most often on the held-out test set — usually because they share very
            similar crime patterns (e.g. same area, same crime type).
          </p>
          <div className="cases-table-scroll">
          <table className="mi-confusion-table">
            <thead><tr><th>Actual suspect</th><th>Predicted instead</th><th>Times</th></tr></thead>
            <tbody>
              {report.top_confusions.map((c, i) => (
                <tr key={i}>
                  <td>{c.true_suspect}</td>
                  <td>{c.predicted_suspect}</td>
                  <td className="mono">{c.count}</td>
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
