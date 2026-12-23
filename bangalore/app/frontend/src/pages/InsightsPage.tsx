import { useRouteResult } from '../hooks/useRouteResult';
import { Link } from 'react-router-dom';
import { ExposureSummary } from '../components/insights/ExposureSummary';
import { RouteTradeoffChart } from '../components/insights/RouteTradeoffChart';
import { CandidateComparisonChart } from '../components/insights/CandidateComparisonChart';
import { RouteComparison } from '../components/routing/RouteComparison';
import { NavigationMap } from '../components/map/NavigationMap';

export function InsightsPage() {
  const { data: response } = useRouteResult();

  if (!response || !response.candidates || response.candidates.length === 0) {
    return (
      <div style={{ 
        flex: 1, 
        display: 'flex', 
        flexDirection: 'column',
        alignItems: 'center', 
        justifyContent: 'center',
        padding: 'var(--sp-8)',
        textAlign: 'center',
        gap: 'var(--sp-6)'
      }}>
        <h1 style={{ fontSize: 'var(--text-3xl)', letterSpacing: '-0.02em' }}>Your route story starts here.</h1>
        <p style={{ color: 'var(--text-secondary)', maxWidth: 500, lineHeight: 1.6 }}>
          Plan a route to compare exposure, travel time and distance across the available corridors.
        </p>
        <Link 
          to="/navigate"
          style={{
            display: 'inline-block',
          }}
          className="btn-primary"
        >
          Plan a route
        </Link>
      </div>
    );
  }

  // Identify recommended route for "Why this route?" text logic
  let recommended = response.candidates.find(c => c.recommended);
  if (!recommended) {
    recommended = [...response.candidates].sort((a, b) => a.preference_rank - b.preference_rank)[0];
  }
  const shortestBaseline = [...response.candidates].sort((a, b) => a.distance_m - b.distance_m)[0];

  let whyThisRouteText = "The recommended route balances exposure against travel efficiency.";
  if (recommended && shortestBaseline && recommended.id !== shortestBaseline.id) {
    const longer = recommended.distance_m > shortestBaseline.distance_m;
    const lowerDose = recommended.dose_ug < shortestBaseline.dose_ug;
    
    if (longer && lowerDose) {
      whyThisRouteText = "Chosen despite the longer distance because it carries a lower estimated inhaled dose.";
    } else if (!longer && lowerDose) {
      whyThisRouteText = "The recommended route is both shorter and lower exposure among the available candidates.";
    } else if (longer && !lowerDose) {
      whyThisRouteText = "This route does not strictly minimize distance or dose independently, but was selected by the combined scoring criteria.";
    }
  }

  return (
    <div style={{ padding: 'var(--sp-8) 0' }}>
      <div style={{ maxWidth: 1000, margin: '0 auto', display: 'flex', flexDirection: 'column', gap: 'var(--sp-12)', padding: '0 var(--sp-6)' }}>

        
        {/* PAGE INTRO */}
        <section>
          <h1 style={{ fontSize: 'var(--text-4xl)', letterSpacing: '-0.02em', marginBottom: 'var(--sp-4)' }}>Same destination. Different exposure.</h1>
          <p style={{ fontSize: 'var(--text-lg)', color: 'var(--text-secondary)', maxWidth: 700, lineHeight: 1.6 }}>
            The routing engine evaluates more than just physical distance and speed. Below is a breakdown of how different corridors affect your estimated inhaled dose.
          </p>
        </section>

        {/* EXPOSURE SUMMARY */}
        <section>
          <ExposureSummary response={response} />
        </section>

        {/* TRADE-OFF STORY */}
        <section>
          <h2 style={{ fontSize: 'var(--text-xl)', marginBottom: 'var(--sp-6)' }}>Distance vs Exposure Trade-off</h2>
          <RouteTradeoffChart response={response} />
        </section>

        {/* CANDIDATE COMPARISON */}
        <section>
          <h2 style={{ fontSize: 'var(--text-xl)', marginBottom: 'var(--sp-6)' }}>Candidate Comparison</h2>
          <CandidateComparisonChart response={response} />
        </section>

        {/* WHY THIS ROUTE & DETAILS */}
        <section style={{ paddingBottom: 'var(--sp-12)' }}>
          <h2 style={{ fontSize: 'var(--text-xl)', marginBottom: 'var(--sp-4)' }}>Why this route?</h2>
          <p style={{ fontSize: 'var(--text-lg)', color: 'var(--text-secondary)', marginBottom: 'var(--sp-8)', maxWidth: 700, lineHeight: 1.6 }}>
            {whyThisRouteText}
          </p>
          <div className="card" style={{ position: 'relative', width: '100%', height: '420px', marginBottom: 'var(--sp-6)', overflow: 'hidden' }}>
            <NavigationMap 
              origin={recommended.route[0] || [0,0]} 
              destination={recommended.route[recommended.route.length - 1] || [0,0]} 
              candidates={response.candidates} 
              selectedCandidateId={recommended.id}
              isLoading={false}
              leftPadding={60}
            />
          </div>
          <RouteComparison response={response} recommended={recommended} stakeHash={response.stake_hash} />
        </section>

      </div>
    </div>
  );
}
