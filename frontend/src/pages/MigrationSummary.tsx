import { useParams } from 'react-router-dom';
import { useQuery } from '@tanstack/react-query';
import { getMigration, downloadExport, exportMigrationJson } from '../services/api';
import {
  BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, Legend, ResponsiveContainer,
} from 'recharts';

export default function MigrationSummary() {
  const { id } = useParams<{ id: string }>();

  const { data: migration, isLoading } = useQuery({
    queryKey: ['migration', id],
    queryFn: () => getMigration(id!),
    enabled: !!id,
  });

  const summary = migration?.state?.migration_summary;

  if (isLoading) return <div className="p-8 text-center text-gray-400">Loading...</div>;
  if (!summary) return <div className="p-8 text-center text-gray-400">Summary not yet available.</div>;

  const { totals, verification_summary: vs, per_asset_table, handled_scenarios, unhandled_scenarios } = summary;

  const kpiData = [
    { label: 'Total Assets', value: totals.assessed, color: 'text-gray-800' },
    { label: 'Pass Rate', value: `${vs.pass_pct}%`, color: 'text-green-600' },
    { label: 'Avg Score', value: `${vs.average_score}%`, color: 'text-blue-600' },
    { label: 'Published', value: totals.published, color: 'text-emerald-600' },
  ];

  const chartData = [
    { name: 'Pass', count: vs.pass, fill: '#22c55e' },
    { name: 'Warning', count: vs.warning, fill: '#eab308' },
    { name: 'Fail', count: vs.fail, fill: '#ef4444' },
  ];

  return (
    <div className="max-w-5xl mx-auto py-8 px-4 space-y-8">
      <div className="flex items-center justify-between">
        <h1 className="text-2xl font-bold">Migration Summary</h1>
        <div className="flex gap-2 flex-wrap">
          {(['csv', 'excel', 'json'] as const).map((fmt) => (
            <button
              key={fmt}
              onClick={() => fmt === 'json' ? exportMigrationJson(id!) : downloadExport(id!, fmt)}
              className="px-3 py-1.5 border rounded text-sm hover:bg-gray-50 uppercase font-medium"
            >
              {fmt}
            </button>
          ))}
        </div>
      </div>

      {/* KPI Cards */}
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
        {kpiData.map(({ label, value, color }) => (
          <div key={label} className="border rounded-lg p-5">
            <p className="text-xs text-gray-500 mb-1">{label}</p>
            <p className={`text-3xl font-bold ${color}`}>{value}</p>
          </div>
        ))}
      </div>

      {/* Results Chart */}
      <div className="border rounded-lg p-6">
        <h2 className="font-semibold mb-4">Results by Status</h2>
        <ResponsiveContainer width="100%" height={220}>
          <BarChart data={chartData} margin={{ top: 0, right: 20, left: 0, bottom: 0 }}>
            <CartesianGrid strokeDasharray="3 3" />
            <XAxis dataKey="name" />
            <YAxis />
            <Tooltip />
            <Bar dataKey="count" fill="#3b82f6" radius={[4, 4, 0, 0]}
              label={{ position: 'top', fontSize: 12 }} />
          </BarChart>
        </ResponsiveContainer>
      </div>

      {/* Per-asset table */}
      <div className="border rounded-lg overflow-hidden">
        <h2 className="font-semibold px-4 py-3 border-b bg-gray-50">Per-Asset Results</h2>
        <div className="overflow-x-auto">
          <table className="w-full text-sm">
            <thead className="bg-gray-50 border-b">
              <tr>
                <th className="text-left px-4 py-2">Asset</th>
                <th className="text-left px-4 py-2">Type</th>
                <th className="text-left px-4 py-2">Strategy</th>
                <th className="text-right px-4 py-2">Score</th>
                <th className="text-center px-4 py-2">Status</th>
                <th className="text-left px-4 py-2">Link</th>
              </tr>
            </thead>
            <tbody>
              {per_asset_table.map((row, i) => (
                <tr key={i} className="border-t hover:bg-gray-50">
                  <td className="px-4 py-2 font-medium">{row.source_name}</td>
                  <td className="px-4 py-2 text-gray-600">{row.type}</td>
                  <td className="px-4 py-2 text-gray-600">{row.strategy}</td>
                  <td className="px-4 py-2 text-right font-mono">{row.score.toFixed(1)}%</td>
                  <td className="px-4 py-2 text-center">
                    <span className={`text-xs px-2 py-1 rounded
                      ${row.status === 'published' ? 'bg-emerald-100 text-emerald-700' :
                        row.status === 'verified' ? 'bg-green-100 text-green-700' :
                        row.status === 'warning' ? 'bg-yellow-100 text-yellow-700' :
                        row.status === 'failed' ? 'bg-red-100 text-red-700' :
                        'bg-gray-100 text-gray-600'}`}>
                      {row.status}
                    </span>
                  </td>
                  <td className="px-4 py-2">
                    {row.publish_url && (
                      <a href={row.publish_url} target="_blank" rel="noreferrer"
                        className="text-blue-600 hover:underline text-xs">Open →</a>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      {/* Handled / Unhandled Scenarios */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="border rounded-lg p-4">
          <h2 className="font-semibold mb-3 text-green-700">Handled Scenarios ({handled_scenarios.length})</h2>
          <ul className="space-y-1">
            {handled_scenarios.map((s, i) => (
              <li key={i} className="text-sm flex items-center gap-2">
                <span className="text-green-500">✓</span> {s}
              </li>
            ))}
          </ul>
        </div>
        <div className="border rounded-lg p-4">
          <h2 className="font-semibold mb-3 text-red-700">Unhandled Scenarios ({unhandled_scenarios.length})</h2>
          <ul className="space-y-1">
            {unhandled_scenarios.map((s, i) => (
              <li key={i} className="text-sm">
                <span className="font-medium">{s.asset_name}</span>
                <span className="text-gray-500 text-xs ml-1">— {s.reason}</span>
              </li>
            ))}
          </ul>
        </div>
      </div>
    </div>
  );
}
