import { useQuery } from '@tanstack/react-query';
import { Link } from 'react-router-dom';
import { getMigrations } from '../services/api';
import { formatDistanceToNow } from 'date-fns';

const STATUS_STYLE: Record<string, string> = {
  running: 'bg-blue-100 text-blue-700',
  completed: 'bg-green-100 text-green-700',
  failed: 'bg-red-100 text-red-700',
  cancelled: 'bg-gray-100 text-gray-600',
  pending: 'bg-yellow-100 text-yellow-700',
};

export default function Home() {
  const { data: migrations = [], isLoading } = useQuery({
    queryKey: ['migrations'],
    queryFn: getMigrations,
    refetchInterval: 15000,
  });

  const running = migrations.filter((m) => m.status === 'running').length;
  const completed = migrations.filter((m) => m.status === 'completed').length;

  return (
    <div className="max-w-5xl mx-auto py-10 px-4">
      <div className="flex items-center justify-between mb-8">
        <div>
          <h1 className="text-3xl font-bold">BI Migration Platform</h1>
          <p className="text-gray-500 mt-1">AI-powered QlikSense · Cognos · Tableau → Power BI</p>
        </div>
        <Link
          to="/migration/new"
          className="px-5 py-2.5 bg-blue-600 text-white rounded-lg hover:bg-blue-700 font-medium"
        >
          + New Migration
        </Link>
      </div>

      {/* Stats */}
      <div className="grid grid-cols-3 gap-4 mb-8">
        <div className="border rounded-lg p-4">
          <p className="text-xs text-gray-500">Total</p>
          <p className="text-2xl font-bold">{migrations.length}</p>
        </div>
        <div className="border rounded-lg p-4">
          <p className="text-xs text-gray-500">Running</p>
          <p className="text-2xl font-bold text-blue-600">{running}</p>
        </div>
        <div className="border rounded-lg p-4">
          <p className="text-xs text-gray-500">Completed</p>
          <p className="text-2xl font-bold text-green-600">{completed}</p>
        </div>
      </div>

      {/* Migrations List */}
      <div className="border rounded-lg overflow-hidden">
        <table className="w-full text-sm">
          <thead className="bg-gray-50 border-b">
            <tr>
              <th className="text-left px-4 py-3 font-medium">Name</th>
              <th className="text-left px-4 py-3 font-medium">Platform</th>
              <th className="text-center px-4 py-3 font-medium">Status</th>
              <th className="text-left px-4 py-3 font-medium">Started</th>
              <th className="px-4 py-3" />
            </tr>
          </thead>
          <tbody>
            {isLoading && (
              <tr>
                <td colSpan={5} className="px-4 py-8 text-center text-gray-400">Loading…</td>
              </tr>
            )}
            {migrations.map((m) => (
              <tr key={m.id} className="border-t hover:bg-gray-50">
                <td className="px-4 py-3 font-medium">{m.name}</td>
                <td className="px-4 py-3 capitalize text-gray-600">{m.source_platform}</td>
                <td className="px-4 py-3 text-center">
                  <span className={`text-xs px-2 py-1 rounded font-medium ${STATUS_STYLE[m.status] ?? ''}`}>
                    {m.status}
                  </span>
                </td>
                <td className="px-4 py-3 text-gray-500">
                  {formatDistanceToNow(new Date(m.created_at), { addSuffix: true })}
                </td>
                <td className="px-4 py-3">
                  <Link
                    to={m.status === 'running' ? `/migration/${m.id}/execute` : `/migration/${m.id}/summary`}
                    className="text-blue-600 hover:underline text-xs"
                  >
                    {m.status === 'running' ? 'Monitor →' : 'View →'}
                  </Link>
                </td>
              </tr>
            ))}
            {!isLoading && migrations.length === 0 && (
              <tr>
                <td colSpan={5} className="px-4 py-12 text-center text-gray-400">
                  No migrations yet. Start your first migration above.
                </td>
              </tr>
            )}
          </tbody>
        </table>
      </div>
    </div>
  );
}
