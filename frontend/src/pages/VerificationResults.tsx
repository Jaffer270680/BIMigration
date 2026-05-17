import { useParams } from 'react-router-dom';
import { useQuery } from '@tanstack/react-query';
import { getMigration } from '../services/api';
import {
  RadarChart, Radar, PolarGrid, PolarAngleAxis, PolarRadiusAxis,
  ResponsiveContainer, Tooltip,
} from 'recharts';
import type { VerificationScores } from '../types';

const DIMENSIONS = [
  { key: 'schema_fidelity', label: 'Schema Fidelity' },
  { key: 'dax_correctness', label: 'DAX Correctness' },
  { key: 'visual_parity', label: 'Visual Parity' },
  { key: 'data_accuracy', label: 'Data Accuracy' },
  { key: 'performance', label: 'Performance' },
];

function scoreToRadar(scores: VerificationScores) {
  return DIMENSIONS.map(({ key, label }) => ({
    subject: label,
    score: scores[key as keyof VerificationScores] as number,
    fullMark: 100,
  }));
}

function StatusPill({ score }: { score: number }) {
  const cls = score >= 90
    ? 'bg-green-100 text-green-700'
    : score >= 70
    ? 'bg-yellow-100 text-yellow-700'
    : 'bg-red-100 text-red-700';
  const label = score >= 90 ? 'PASS' : score >= 70 ? 'WARNING' : 'FAIL';
  return <span className={`text-xs px-2 py-1 rounded font-semibold ${cls}`}>{label}</span>;
}

export default function VerificationResults() {
  const { id } = useParams<{ id: string }>();

  const { data: migration } = useQuery({
    queryKey: ['migration', id],
    queryFn: () => getMigration(id!),
    enabled: !!id,
  });

  const scores = migration?.state?.verification_scores ?? {};
  const firstAsset = Object.entries(scores)[0];

  return (
    <div className="max-w-5xl mx-auto py-8 px-4">
      <h1 className="text-2xl font-bold mb-6">Verification Results</h1>

      {firstAsset && (
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-8 mb-8">
          <div className="border rounded-lg p-6">
            <h2 className="font-semibold mb-4">{firstAsset[0]} – Score Radar</h2>
            <ResponsiveContainer width="100%" height={280}>
              <RadarChart data={scoreToRadar(firstAsset[1])}>
                <PolarGrid />
                <PolarAngleAxis dataKey="subject" tick={{ fontSize: 11 }} />
                <PolarRadiusAxis angle={90} domain={[0, 100]} tick={{ fontSize: 10 }} />
                <Radar name="Score" dataKey="score" stroke="#3b82f6" fill="#3b82f6" fillOpacity={0.3} />
                <Tooltip />
              </RadarChart>
            </ResponsiveContainer>
          </div>
          <div className="border rounded-lg p-6 space-y-3">
            <h2 className="font-semibold mb-2">Dimension Breakdown</h2>
            {DIMENSIONS.map(({ key, label }) => {
              const val = (firstAsset[1][key as keyof VerificationScores] as number) ?? 0;
              return (
                <div key={key}>
                  <div className="flex justify-between text-sm mb-1">
                    <span>{label}</span>
                    <span className="font-mono">{val.toFixed(1)}%</span>
                  </div>
                  <div className="w-full bg-gray-200 rounded-full h-2">
                    <div
                      className={`h-2 rounded-full ${val >= 90 ? 'bg-green-500' : val >= 70 ? 'bg-yellow-400' : 'bg-red-500'}`}
                      style={{ width: `${val}%` }}
                    />
                  </div>
                </div>
              );
            })}
          </div>
        </div>
      )}

      {/* Per-asset table */}
      <div className="border rounded-lg overflow-hidden">
        <table className="w-full text-sm">
          <thead className="bg-gray-50">
            <tr>
              <th className="text-left px-4 py-3 font-medium">Asset</th>
              <th className="text-right px-4 py-3 font-medium">Composite</th>
              <th className="text-right px-4 py-3 font-medium">Schema</th>
              <th className="text-right px-4 py-3 font-medium">DAX</th>
              <th className="text-right px-4 py-3 font-medium">Visual</th>
              <th className="text-center px-4 py-3 font-medium">Status</th>
            </tr>
          </thead>
          <tbody>
            {Object.entries(scores).map(([assetId, s]) => (
              <tr key={assetId} className="border-t hover:bg-gray-50">
                <td className="px-4 py-3 font-mono text-xs">{assetId.slice(0, 8)}…</td>
                <td className="px-4 py-3 text-right font-semibold">{s.composite_score.toFixed(1)}%</td>
                <td className="px-4 py-3 text-right text-gray-600">{s.schema_fidelity.toFixed(0)}%</td>
                <td className="px-4 py-3 text-right text-gray-600">{s.dax_correctness.toFixed(0)}%</td>
                <td className="px-4 py-3 text-right text-gray-600">{s.visual_parity.toFixed(0)}%</td>
                <td className="px-4 py-3 text-center"><StatusPill score={s.composite_score} /></td>
              </tr>
            ))}
            {Object.keys(scores).length === 0 && (
              <tr>
                <td colSpan={6} className="px-4 py-8 text-center text-gray-400">
                  No verification results yet
                </td>
              </tr>
            )}
          </tbody>
        </table>
      </div>
    </div>
  );
}
