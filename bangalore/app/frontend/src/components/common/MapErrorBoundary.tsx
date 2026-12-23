import { Component, ErrorInfo, ReactNode } from 'react';

interface Props { children: ReactNode; }
interface State { failed: boolean; }

/** Keeps a MapLibre rendering fault from unmounting the route dashboard. */
export class MapErrorBoundary extends Component<Props, State> {
  state: State = { failed: false };

  static getDerivedStateFromError(): State {
    return { failed: true };
  }

  componentDidCatch(error: Error, info: ErrorInfo) {
    console.error('Map rendering failed without affecting the journey.', error, info);
  }

  render() {
    if (this.state.failed) {
      return (
        <div style={{ height: '100%', display: 'grid', placeItems: 'center', background: 'var(--surface-deep)', color: 'var(--text-secondary)', padding: 'var(--sp-6)', textAlign: 'center' }}>
          Map rendering is temporarily unavailable. Your route and live journey are still active.
        </div>
      );
    }
    return this.props.children;
  }
}
