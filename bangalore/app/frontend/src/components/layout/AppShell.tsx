import { NavLink, Outlet, useLocation } from 'react-router-dom';
import { Map, Navigation, Settings, Wind } from 'lucide-react';
import { TopNav } from './TopNav';
import { Footer } from './Footer';
import { isNative } from '../../lib/platform';

const IMMERSIVE_PATHS = ['/navigate', '/environment', '/equilibrium', '/go'];

const TABS = [
  { to: '/navigate', label: 'Directions', icon: <Map size={20} /> },
  { to: '/go', label: 'Navigate', icon: <Navigation size={20} /> },
  { to: '/environment', label: 'Live air', icon: <Wind size={20} /> },
  { to: '/settings', label: 'Settings', icon: <Settings size={20} /> },
];

export function AppShell() {
  const location = useLocation();
  const isImmersive = IMMERSIVE_PATHS.includes(location.pathname);
  const native = isNative();

  return (
    <div className={native ? 'native-app' : undefined} style={{ display: 'flex', flexDirection: 'column', height: isImmersive ? '100dvh' : undefined, minHeight: '100dvh', width: '100%' }}>
      <TopNav />
      <main style={{
        flex: 1,
        display: 'flex',
        flexDirection: 'column',
        width: '100%',
        // Immersive pages: main fills remaining space, no overflow
        ...(isImmersive ? { minHeight: 0, overflow: 'hidden' } : {}),
      }}>
        <Outlet />
      </main>
      {!isImmersive && !native && <Footer />}
      <nav className="tab-bar" aria-label="Main">
        {TABS.map(t => (
          <NavLink key={t.to} to={t.to} className={({ isActive }) => (isActive ? 'active' : undefined)}>
            {t.icon}{t.label}
          </NavLink>
        ))}
      </nav>
    </div>
  );
}
