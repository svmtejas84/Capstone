import { ReactNode, useEffect } from 'react';

/** The app has one look: warm paper. Kept as a provider so pages can stay unchanged. */
export function ThemeProvider({ children }: { children: ReactNode }) {
  useEffect(() => { document.documentElement.dataset.theme = 'light'; }, []);
  return <>{children}</>;
}

export function useTheme() {
  return { theme: 'light' as const };
}
