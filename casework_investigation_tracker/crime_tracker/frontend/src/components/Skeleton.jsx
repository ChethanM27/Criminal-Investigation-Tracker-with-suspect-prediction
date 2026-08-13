export function SkeletonBlock({ width = '100%', height = 16, style = {} }) {
  return <div className="skeleton" style={{ width, height, ...style }} />;
}

export function SkeletonStatCards({ count = 4 }) {
  return (
    <div style={{ display: 'grid', gridTemplateColumns: `repeat(${count}, 1fr)`, gap: 14, marginBottom: 16 }}>
      {Array.from({ length: count }).map((_, i) => (
        <div key={i} className="surface-card" style={{ padding: 18 }}>
          <SkeletonBlock width={28} height={28} style={{ borderRadius: 8, marginBottom: 14 }} />
          <SkeletonBlock width="60%" height={22} style={{ marginBottom: 8 }} />
          <SkeletonBlock width="80%" height={11} />
        </div>
      ))}
    </div>
  );
}

export function SkeletonTable({ rows = 6, cols = 5 }) {
  return (
    <div className="surface-card" style={{ padding: 16 }}>
      {Array.from({ length: rows }).map((_, r) => (
        <div key={r} style={{ display: 'flex', gap: 20, padding: '12px 4px', borderBottom: r < rows - 1 ? '1px solid var(--line-soft)' : 'none' }}>
          {Array.from({ length: cols }).map((__, c) => (
            <SkeletonBlock key={c} width={c === 0 ? '14%' : `${100 / cols}%`} height={13} />
          ))}
        </div>
      ))}
    </div>
  );
}

export function SkeletonCardGrid({ count = 8 }) {
  return (
    <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(220px, 1fr))', gap: 12 }}>
      {Array.from({ length: count }).map((_, i) => (
        <div key={i} className="surface-card" style={{ padding: 16 }}>
          <SkeletonBlock width="70%" height={15} style={{ marginBottom: 8 }} />
          <SkeletonBlock width="40%" height={11} style={{ marginBottom: 14 }} />
          <SkeletonBlock width="90%" height={11} style={{ marginBottom: 6 }} />
          <SkeletonBlock width="60%" height={11} />
        </div>
      ))}
    </div>
  );
}
