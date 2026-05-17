import { useParams } from 'react-router-dom';
import { useQuery } from '@tanstack/react-query';
import { getMigration } from '../services/api';
import { useEventSource } from '../hooks/useEventSource';
import { useMigrationStore } from '../store/migrationStore';
import type { AgentEvent } from '../types';
import { formatDistanceToNow } from 'date-fns';

const AGENTS = [
  'assessment', 'planner', 'classifier', 'metadata_extraction',
  'model_creation', 'report_creation', 'verifier', 'remediator', 'publisher', 'summary',
];

const LOG_COLORS: Record<string, string> = {
  assessment: 'text-purple-400',
  planner: 'text-blue-400',
  classifier: 'text-cyan-400',
  metadata_extraction: 'text-yellow-400',
  model_creation: 'text-orange-400',
  report_creation: 'text-pink-400',
  verifier: 'text-green-400',
  remediator: 'text-red-400',
  publisher: 'text-emerald-400',
  summary: 'text-white',
};

export default function ExecutionMonitor() {
  const { id } = useParams<{ id: string }>();
  const appendEvent = useMigrationStore((s) => s.appendEvent);
  const liveEvents = useMigrationStore((s) => s.liveEvents);

  const { data: migration } = useQuery({
    queryKey: ['migration', id],
    queryFn: () => getMigration(id!),
    refetchInterval: 5000,
    enabled: !!id,
  });

  const { connected } = useEventSource(id ?? null, {
    onEvent: appendEvent,
  });

  const activeAgents = new Set(liveEvents.map((e) => e.agent));
  const completedAgents = new Set(
    liveEvents.filter((e) => e.event === 'completed' || e.event === 'generated').map((e) => e.agent)
  );

  return (
    <div className="max-w-5xl mx-auto py-8 px-4">
      <div className="flex items-center justify-between mb-6">
        <h1 className="text-2xl font-bold">Execution Monitor</h1>
        <div className={`flex items-center gap-2 text-sm ${connected ? 'text-green-600' : 'text-gray-400'}`}>
          <div className={`w-2 h-2 rounded-full ${connected ? 'bg-green-500 animate-pulse' : 'bg-gray-300'}`} />
          {connected ? 'Live' : 'Disconnected'}
        </div>
      </div>

      {/* Agent Pipeline Stepper */}
      <div className="flex items-center overflow-x-auto gap-1 mb-8 pb-2">
        {AGENTS.map((agent, i) => {
          const isDone = completedAgents.has(agent);
          const isActive = activeAgents.has(agent) && !isDone;
          return (
            <div key={agent} className="flex items-center gap-1 shrink-0">
              <div className={`px-3 py-1.5 rounded text-xs font-medium capitalize
                ${isDone ? 'bg-green-100 text-green-700 border border-green-300' :
                  isActive ? 'bg-blue-100 text-blue-700 border border-blue-400 animate-pulse' :
                  'bg-gray-100 text-gray-400 border border-gray-200'}`}>
                {agent.replace('_', ' ')}
              </div>
              {i < AGENTS.length - 1 && <div className="text-gray-300 text-xs">→</div>}
            </div>
          );
        })}
      </div>

      {/* Current Asset */}
      {migration?.state?.migration_plan && (
        <div className="border rounded-lg p-4 mb-6 bg-gray-50">
          <p className="text-sm font-medium text-gray-600 mb-1">Migration Plan</p>
          <p className="font-semibold">{migration.state.migration_plan.length} assets queued</p>
        </div>
      )}

      {/* Log Console */}
      <div className="bg-gray-900 rounded-lg p-4 h-80 overflow-y-auto font-mono text-xs">
        {liveEvents.length === 0 && (
          <p className="text-gray-500">Waiting for events...</p>
        )}
        {liveEvents.map((event, i) => (
          <div key={i} className="mb-1">
            <span className="text-gray-500">{new Date(event.timestamp).toLocaleTimeString()} </span>
            <span className={LOG_COLORS[event.agent] ?? 'text-gray-300'}>[{event.agent}] </span>
            <span className="text-gray-200">{event.event} </span>
            <span className="text-gray-400">{JSON.stringify(event.data)}</span>
          </div>
        ))}
      </div>

      {/* Status */}
      {migration?.status && (
        <div className={`mt-4 px-4 py-2 rounded text-sm font-medium inline-block
          ${migration.status === 'completed' ? 'bg-green-100 text-green-800' :
            migration.status === 'failed' ? 'bg-red-100 text-red-800' :
            migration.status === 'running' ? 'bg-blue-100 text-blue-800' :
            'bg-gray-100 text-gray-700'}`}>
          Status: {migration.status}
        </div>
      )}
    </div>
  );
}
