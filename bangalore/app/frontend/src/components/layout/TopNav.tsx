import { useState } from 'react';
import { NavLink } from 'react-router-dom';
import { Menu, X, Wind } from 'lucide-react';
import { DataFreshnessChip } from '../data/DataFreshness';

const navLinks = [
  { to: '/navigate', label: 'Directions' },
  { to: '/go', label: 'Navigate' },
  { to: '/environment', label: 'Live air' },
  { to: '/insights', label: 'Insights' },
  { to: '/equilibrium', label: 'Allocation' },
  { to: '/audit', label: 'Audit' },
  { to: '/how-it-works', label: 'Methodology' },
  { to: '/settings', label: 'Settings' },
];

export function TopNav() {
  const [mobileOpen, setMobileOpen] = useState(false);
  return (
    <>
      <nav style={{
        position: 'sticky', top: 0, zIndex: 500, height: 'var(--nav-height)',
        display: 'flex', alignItems: 'center', gap: 20, padding: '0 20px',
        background: 'rgba(246, 242, 232, 0.92)', backdropFilter: 'blur(10px)', borderBottom: '1px solid var(--border-default)',
      }}>
        <NavLink to="/" onClick={() => setMobileOpen(false)} style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
          <span style={{ width: 30, height: 30, borderRadius: 9, background: 'var(--accent)', display: 'grid', placeItems: 'center' }}>
            <Wind size={17} color="#FBF9F3" />
          </span>
          <span style={{ fontFamily: 'var(--font-display)', fontSize: 'var(--text-lg)', fontWeight: 600, whiteSpace: 'nowrap' }}>Fudge Routing</span>
          <span className="nav-city" style={{ fontSize: 'var(--text-xs)', color: 'var(--text-muted)', marginTop: 4 }}>Bengaluru</span>
        </NavLink>

        <div className="desktop-nav" style={{ display: 'flex', gap: 4, alignItems: 'center', marginLeft: 12 }}>
          {navLinks.map(link => (
            <NavLink key={link.to} to={link.to} style={({ isActive }) => ({
              fontSize: 'var(--text-sm)', fontWeight: 600, padding: '7px 12px', borderRadius: 999,
              color: isActive ? 'var(--accent)' : 'var(--text-secondary)',
              background: isActive ? 'var(--accent-dim)' : 'transparent',
            })}>{link.label}</NavLink>
          ))}
        </div>

        <div style={{ marginLeft: 'auto', display: 'flex', alignItems: 'center', gap: 8 }}>
          <DataFreshnessChip />
          <button className="mobile-nav-controls" onClick={() => setMobileOpen(!mobileOpen)} aria-label="Toggle navigation" style={{ display: 'none', padding: 6 }}>
            {mobileOpen ? <X size={22} /> : <Menu size={22} />}
          </button>
        </div>
      </nav>

      {mobileOpen && (
        <div style={{ position: 'fixed', top: 'var(--nav-height)', left: 0, right: 0, bottom: 0, background: 'var(--paper)', zIndex: 499, display: 'flex', flexDirection: 'column', padding: 20, gap: 8 }}>
          {navLinks.map(link => (
            <NavLink key={link.to} to={link.to} onClick={() => setMobileOpen(false)} style={({ isActive }) => ({
              fontSize: 'var(--text-lg)', padding: '10px 14px', borderRadius: 12,
              color: isActive ? 'var(--accent)' : 'var(--text-primary)', background: isActive ? 'var(--accent-dim)' : 'transparent',
            })}>{link.label}</NavLink>
          ))}
        </div>
      )}

      <style>{`
        @media (max-width: 520px) {
          .nav-city { display: none; }
          nav { gap: 10px !important; padding: 0 12px !important; }
        }
        @media (max-width: 1240px) {
          .desktop-nav { display: none !important; }
          .mobile-nav-controls { display: flex !important; }
        }
      `}</style>
    </>
  );
}
