import { Inbox, AlertTriangle, RotateCw } from 'lucide-react';

export default function EmptyState({ icon: Icon = Inbox, title, description, action, isError = false }) {
  const ActualIcon = isError ? AlertTriangle : Icon;
  return (
    <div className="empty-state">
      <div className="empty-state__icon">
        <ActualIcon size={20} color={isError ? 'var(--red)' : 'var(--text-muted)'} />
      </div>
      <div className="empty-state__title">{title}</div>
      {description && <div className="empty-state__desc">{description}</div>}
      {action && <div style={{ marginTop: 16 }}>{action}</div>}
    </div>
  );
}

export function RetryButton({ onClick }) {
  return (
    <button className="btn btn-ghost" onClick={onClick}>
      <RotateCw size={14} /> Try again
    </button>
  );
}
