import { useState, useCallback } from 'react';
import { locate } from '../lib/locate';

export function useGeolocation() {
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  /** Resolves [lat, lon] inside Bengaluru, or rejects with a message the user can act on. */
  const getCurrentLocation = useCallback(async (): Promise<[number, number]> => {
    setLoading(true);
    setError(null);
    try {
      const fix = await locate({ requireCity: true });
      return [fix.lat, fix.lon];
    } catch (e) {
      const msg = e instanceof Error ? e.message : 'Could not get your location.';
      setError(msg);
      throw new Error(msg);
    } finally {
      setLoading(false);
    }
  }, []);

  return { getCurrentLocation, loading, error };
}
