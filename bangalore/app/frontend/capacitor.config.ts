import type { CapacitorConfig } from '@capacitor/cli';

const config: CapacitorConfig = {
  appId: 'app.fudgerouting',
  appName: 'Fudge Routing',
  webDir: 'dist',
  android: {
    allowMixedContent: true,
  },
  server: {
    androidScheme: 'https',
    cleartext: true,
  },
  plugins: {
    // Native HTTP: requests to the laptop backend (http://192.168.x.x) bypass CORS and mixed-content rules.
    CapacitorHttp: { enabled: true },
    SplashScreen: { launchShowDuration: 900, backgroundColor: '#ECE6D6', showSpinner: false },
    StatusBar: { overlaysWebView: false, backgroundColor: '#F6F2E8', style: 'LIGHT' },
  },
};

export default config;
