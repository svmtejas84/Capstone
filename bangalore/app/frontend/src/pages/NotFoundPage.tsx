export function NotFoundPage() {
  return (
    <div style={{ padding: 'var(--sp-24) var(--sp-6)', textAlign: 'center', flex: 1, display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
      <div>
        <h1 style={{ fontSize: 'var(--text-4xl)', marginBottom: 'var(--sp-4)', color: 'var(--high-risk)' }}>404</h1>
        <p style={{ color: 'var(--text-secondary)' }}>Resource not found.</p>
      </div>
    </div>
  );
}
