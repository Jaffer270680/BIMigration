import { useEffect, useRef, useState, useCallback } from 'react';
import type { AgentEvent } from '../types';

interface UseEventSourceOptions {
  onEvent?: (event: AgentEvent) => void;
  onDone?: (status: string) => void;
  onError?: (error: Event) => void;
}

export function useEventSource(migrationId: string | null, options: UseEventSourceOptions = {}) {
  const [events, setEvents] = useState<AgentEvent[]>([]);
  const [connected, setConnected] = useState(false);
  const esRef = useRef<EventSource | null>(null);
  const retryCountRef = useRef(0);
  const maxRetries = 10;

  const connect = useCallback(() => {
    if (!migrationId) return;

    const baseUrl = import.meta.env.VITE_API_URL || 'http://localhost:8000/api';
    const es = new EventSource(`${baseUrl}/migrations/${migrationId}/stream`);
    esRef.current = es;

    es.addEventListener('agent_update', (e: MessageEvent) => {
      const event: AgentEvent = JSON.parse(e.data);
      setEvents((prev) => [...prev, event]);
      options.onEvent?.(event);
    });

    es.addEventListener('migration_done', (e: MessageEvent) => {
      const { status } = JSON.parse(e.data);
      options.onDone?.(status);
      es.close();
      setConnected(false);
    });

    es.addEventListener('error', (e: Event) => {
      options.onError?.(e);
      es.close();
      setConnected(false);

      if (retryCountRef.current < maxRetries) {
        retryCountRef.current += 1;
        const delay = Math.min(1000 * 2 ** retryCountRef.current, 30000);
        setTimeout(connect, delay);
      }
    });

    es.onopen = () => {
      setConnected(true);
      retryCountRef.current = 0;
    };
  }, [migrationId]);

  useEffect(() => {
    connect();
    return () => {
      esRef.current?.close();
    };
  }, [connect]);

  const clearEvents = () => setEvents([]);

  return { events, connected, clearEvents };
}
