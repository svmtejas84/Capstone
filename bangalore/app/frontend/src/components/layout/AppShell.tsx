import { Outlet, useLocation } from 'react-router-dom';
import { TopNav } from './TopNav';
import { Footer } from './Footer';

const IMMERSIVE_PATHS = ['/navigate', '/environment', '/equilibrium'];

export function AppShell() {
  const location = useLocation();
  const isImmersive = IMMERSIVE_PATHS.includes(location.pathname);

  return (
    <div style={{ display: 'flex', flexDirection: 'column', minHeight: '100dvh', width: '100%' }}>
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
      {!isImmersive && <Footer />}
    </div>
  );
}
