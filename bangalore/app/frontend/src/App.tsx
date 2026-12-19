import { BrowserRouter, Routes, Route } from 'react-router-dom';
import { ThemeProvider } from './context/ThemeProvider';
import { JourneyProvider } from './context/JourneyContext';
import { AppShell } from './components/layout/AppShell';
import { HomePage } from './pages/HomePage';
import { NavigatePage } from './pages/NavigatePage';
import { InsightsPage } from './pages/InsightsPage';
import { EnvironmentPage } from './pages/EnvironmentPage';
import { EquilibriumPage } from './pages/EquilibriumPage';
import { AuditPage } from './pages/AuditPage';
import { HowItWorksPage } from './pages/HowItWorksPage';
import { NotFoundPage } from './pages/NotFoundPage';
import { GoPage } from './pages/GoPage';
import { SettingsPage } from './pages/SettingsPage';
import { PrivacyPage } from './pages/PrivacyPage';
import { NativeBridge } from './components/layout/NativeBridge';

export default function App() {
  return (
    <ThemeProvider>
      <JourneyProvider>
        <BrowserRouter>
        <NativeBridge />
        <Routes>
          <Route element={<AppShell />}>
            <Route path="/" element={<HomePage />} />
            <Route path="/navigate" element={<NavigatePage />} />
            <Route path="/go" element={<GoPage />} />
            <Route path="/settings" element={<SettingsPage />} />
            <Route path="/privacy" element={<PrivacyPage />} />
            <Route path="/insights" element={<InsightsPage />} />
            <Route path="/environment" element={<EnvironmentPage />} />
            <Route path="/equilibrium" element={<EquilibriumPage />} />
            <Route path="/audit" element={<AuditPage />} />
            <Route path="/how-it-works" element={<HowItWorksPage />} />
            <Route path="*" element={<NotFoundPage />} />
          </Route>
        </Routes>
      </BrowserRouter>
      </JourneyProvider>
    </ThemeProvider>
  );
}
