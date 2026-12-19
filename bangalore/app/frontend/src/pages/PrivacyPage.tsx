/** Shown from Settings and by Health Connect ("Privacy policy" in its permission screen). */
export function PrivacyPage() {
  return (
    <div className="page-narrow" style={{ lineHeight: 1.6 }}>
      <h1 style={{ fontSize: 'var(--text-3xl)' }}>Privacy and health data</h1>
      <p>Fudge Routing is a research prototype from a capstone project on pollution-aware routing in Bengaluru.</p>
      <h2 style={{ fontSize: 'var(--text-xl)' }}>Location</h2>
      <p>Your location is used on your phone to guide you and to record the trip you choose to save. Route requests send your start and destination to the Fudge Routing server you set in Settings, which is your own laptop or server. Nothing is sent anywhere else.</p>
      <h2 style={{ fontSize: 'var(--text-xl)' }}>Samsung Health and Health Connect</h2>
      <p>With your permission the app writes each finished trip to Health Connect as an exercise session with its distance and GPS route, so it appears in Samsung Health. It reads heart rate only for the time of a trip, to show it while you navigate. Health data stays on your phone and in Health Connect; it is not uploaded to the Fudge Routing server or to anyone else. You can remove access at any time in Health Connect.</p>
      <h2 style={{ fontSize: 'var(--text-xl)' }}>Strava</h2>
      <p>If you connect Strava, the server keeps your Strava sign-in tokens so it can upload the trips you choose and read your recent activities to estimate the air you breathed. Disconnecting deletes the tokens and revokes access.</p>
      <h2 style={{ fontSize: 'var(--text-xl)' }}>Trip history</h2>
      <p>A summary of your last 25 trips (distance, time, estimated PM2.5 dose) is stored only on this device.</p>
    </div>
  );
}
