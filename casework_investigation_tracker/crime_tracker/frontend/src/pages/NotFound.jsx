import { Link } from 'react-router-dom';
import { SearchX } from 'lucide-react';

export default function NotFound() {
  return (
    <div className="empty-state" style={{ minHeight: '60vh' }}>
      <div className="empty-state__icon">
        <SearchX size={20} color="var(--text-muted)" />
      </div>
      <div className="empty-state__title">Page not found</div>
      <div className="empty-state__desc">
        This page doesn't exist, or the case/suspect it points to may have been removed.
      </div>
      <Link to="/" className="btn btn-primary" style={{ marginTop: 18 }}>Back to dashboard</Link>
    </div>
  );
}
