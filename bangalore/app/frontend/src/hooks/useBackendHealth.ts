import { useState, useEffect, useRef } from 'react';
import { getHealth } from '../api/client';

interface BackendHealthState {
  status: 'loading' | 'online' | 'offline';
}

export function useBackendHealth() {
  const [state, setState] = useState<BackendHealthState>({ status: 'loading' });
  const checkedRef = useRef(false);

  useEffect(() => {
    if (checkedRef.current) return;
    checkedRef.current = true;

    getHealth()
      .then(() => setState({ status: 'online' }))
      .catch(() => setState({ status: 'offline' }));
  }, []);

  return state;
}
