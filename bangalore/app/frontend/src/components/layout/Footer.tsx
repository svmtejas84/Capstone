export function Footer() {
  return (
    <footer style={{ borderTop: '1px solid var(--border-default)', padding: '16px 0', color: 'var(--text-muted)', fontSize: 'var(--text-xs)' }}>
      <div className="container" style={{ display: 'flex', justifyContent: 'space-between', flexWrap: 'wrap', gap: 8 }}>
        <span>Clean Air Routes · Bengaluru · capstone research prototype</span>
        <span>Map data © OpenStreetMap contributors · Air data: OpenAQ, WAQI, Open-Meteo (CAMS)</span>
      </div>
    </footer>
  );
}
