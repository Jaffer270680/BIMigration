import { useState } from 'react';
import { useParams } from 'react-router-dom';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import MonacoEditor from '@monaco-editor/react';
import { getHILReviews, submitHILDecision, batchApproveHIL } from '../services/api';
import type { HILReview } from '../types';
import { formatDistanceToNow } from 'date-fns';

export default function HILReviewPanel() {
  const { id: migrationId } = useParams<{ id: string }>();
  const queryClient = useQueryClient();
  const [selected, setSelected] = useState<HILReview | null>(null);
  const [editedDax, setEditedDax] = useState('');
  const [rationale, setRationale] = useState('');

  const { data: reviews = [] } = useQuery({
    queryKey: ['hil-reviews', migrationId],
    queryFn: () => getHILReviews(migrationId!),
    refetchInterval: 10000,
    enabled: !!migrationId,
  });

  const decideMutation = useMutation({
    mutationFn: (params: { reviewId: string; decision: string }) =>
      submitHILDecision(migrationId!, params.reviewId, {
        decision: params.decision,
        rationale,
        edited_dax: editedDax,
      }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['hil-reviews', migrationId] });
      setSelected(null);
      setRationale('');
      setEditedDax('');
    },
  });

  const batchMutation = useMutation({
    mutationFn: (ids: string[]) => batchApproveHIL(migrationId!, ids),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['hil-reviews', migrationId] }),
  });

  const pending = reviews.filter((r) => r.status === 'pending');
  const resolved = reviews.filter((r) => r.status === 'resolved');

  const slaColor = (deadline: string) => {
    const remaining = new Date(deadline).getTime() - Date.now();
    if (remaining < 3600000) return 'bg-red-100 text-red-700';
    if (remaining < 7200000) return 'bg-yellow-100 text-yellow-700';
    return 'bg-green-100 text-green-700';
  };

  return (
    <div className="max-w-5xl mx-auto py-8 px-4">
      <div className="flex items-center justify-between mb-6">
        <h1 className="text-2xl font-bold">HIL Review Panel</h1>
        {pending.length > 0 && (
          <button
            onClick={() => batchMutation.mutate(pending.map((r) => r.id))}
            disabled={batchMutation.isPending}
            className="px-4 py-2 bg-green-600 text-white rounded text-sm hover:bg-green-700"
          >
            Batch Approve All Low-Risk ({pending.length})
          </button>
        )}
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Review Queue */}
        <div>
          <h2 className="text-sm font-semibold text-gray-500 mb-3">PENDING ({pending.length})</h2>
          <div className="space-y-3">
            {pending.map((review) => (
              <button
                key={review.id}
                onClick={() => { setSelected(review); setEditedDax(review.generated_dax || ''); }}
                className={`w-full text-left border rounded-lg p-4 hover:border-blue-400 transition
                  ${selected?.id === review.id ? 'border-blue-500 bg-blue-50' : ''}`}
              >
                <div className="flex items-start justify-between gap-2">
                  <div>
                    <p className="font-medium text-sm">{review.asset_id}</p>
                    <p className="text-xs text-gray-500 mt-1">{review.trigger_reason}</p>
                  </div>
                  {review.sla_deadline && (
                    <span className={`text-xs px-2 py-1 rounded shrink-0 ${slaColor(review.sla_deadline)}`}>
                      {formatDistanceToNow(new Date(review.sla_deadline), { addSuffix: true })}
                    </span>
                  )}
                </div>
              </button>
            ))}
            {pending.length === 0 && (
              <p className="text-gray-400 text-sm text-center py-8">No pending reviews</p>
            )}
          </div>

          <h2 className="text-sm font-semibold text-gray-500 mb-3 mt-6">RESOLVED ({resolved.length})</h2>
          <div className="space-y-2">
            {resolved.slice(0, 5).map((review) => (
              <div key={review.id} className="border rounded p-3 bg-gray-50 flex items-center justify-between">
                <p className="text-sm">{review.asset_id}</p>
                <span className={`text-xs px-2 py-1 rounded
                  ${review.reviewer_decision === 'approve' ? 'bg-green-100 text-green-700' : 'bg-gray-100 text-gray-600'}`}>
                  {review.reviewer_decision}
                </span>
              </div>
            ))}
          </div>
        </div>

        {/* Detail Panel */}
        {selected && (
          <div className="border rounded-lg p-6 space-y-4">
            <h3 className="font-semibold">Review Details</h3>
            <div className="text-sm space-y-1">
              <p><span className="font-medium">Asset:</span> {selected.asset_id}</p>
              <p><span className="font-medium">Reason:</span> {selected.trigger_reason}</p>
            </div>

            <div>
              <p className="text-xs font-semibold text-gray-500 mb-2">LLM EXPLANATION</p>
              <pre className="bg-gray-50 rounded p-3 text-xs whitespace-pre-wrap">{selected.llm_explanation}</pre>
            </div>

            {selected.source_expression && (
              <div>
                <p className="text-xs font-semibold text-gray-500 mb-2">SOURCE EXPRESSION</p>
                <pre className="bg-yellow-50 rounded p-3 text-xs">{selected.source_expression}</pre>
              </div>
            )}

            {selected.generated_dax && (
              <div>
                <p className="text-xs font-semibold text-gray-500 mb-2">GENERATED DAX (editable)</p>
                <MonacoEditor
                  height="120px"
                  language="plaintext"
                  value={editedDax}
                  onChange={(v) => setEditedDax(v ?? '')}
                  options={{ minimap: { enabled: false }, fontSize: 12 }}
                />
              </div>
            )}

            <div>
              <label className="text-xs font-semibold text-gray-500">RATIONALE</label>
              <textarea
                value={rationale}
                onChange={(e) => setRationale(e.target.value)}
                placeholder="Optional decision rationale..."
                className="w-full border rounded px-3 py-2 text-sm mt-1 h-20"
              />
            </div>

            <div className="flex gap-2 flex-wrap">
              {(['approve', 'edit_approve', 'reject', 'skip'] as const).map((action) => (
                <button
                  key={action}
                  onClick={() => decideMutation.mutate({ reviewId: selected.id, decision: action })}
                  disabled={decideMutation.isPending}
                  className={`px-4 py-2 rounded text-sm capitalize font-medium
                    ${action === 'approve' || action === 'edit_approve' ? 'bg-green-600 text-white hover:bg-green-700' :
                      action === 'reject' ? 'bg-red-600 text-white hover:bg-red-700' :
                      'bg-gray-200 text-gray-700 hover:bg-gray-300'}`}
                >
                  {action.replace('_', ' ')}
                </button>
              ))}
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
