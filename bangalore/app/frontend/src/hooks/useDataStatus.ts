import { useEffect, useSyncExternalStore } from 'react';
import { DataStatus, getDataStatus, refreshData } from '../api/client';

/* One shared poller for "when was the data fetched, and from where". */

interface State { status: DataStatus | null; error: string | null; refreshing: boolean; }

let state: State = { status: null, error: null, refreshing: false };
const listeners = new Set<() => void>();
let timer: number | null = null;
let users = 0;

function set(next: Partial<State>) {
  state = { ...state, ...next };
  listeners.forEach(l => l());
}

async function poll() {
  try {
    set({ status: await getDataStatus(), error: null });
  } catch (e) {
    set({ error: e instanceof Error ? e.message : 'Backend unavailable' });
  }
}

export function publishDataStatus(status: DataStatus | undefined | null) {
  if (status) set({ status });
}

export async function forceRefresh() {
  if (state.refreshing) return;
  set({ refreshing: true });
  try {
    set({ status: await refreshData(), error: null });
  } catch (e) {
    set({ error: e instanceof Error ? e.message : 'Refresh failed' });
  } finally {
    set({ refreshing: false });
  }
}

export function useDataStatus() {
  useEffect(() => {
    users += 1;
    if (timer === null) {
      void poll();
      timer = window.setInterval(poll, 60_000);
    }
    return () => {
      users -= 1;
      if (users === 0 && timer !== null) { window.clearInterval(timer); timer = null; }
    };
  }, []);
  return useSyncExternalStore(
    (l) => { listeners.add(l); return () => listeners.delete(l); },
    () => state,
  );
}
