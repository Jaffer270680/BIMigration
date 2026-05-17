import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { z } from 'zod';
import { useMutation } from '@tanstack/react-query';
import { createMigration } from '../services/api';
import type { NewMigrationRequest } from '../types';

const schema = z.object({
  name: z.string().min(3, 'Name must be at least 3 characters'),
  source_platform: z.enum(['qliksense', 'cognos', 'tableau']),
  source_url: z.string().url('Must be a valid URL'),
  source_api_key: z.string().min(1, 'API key is required'),
  target_workspace_id: z.string().min(1, 'Workspace ID is required'),
  publish_mode: z.enum(['CreateNew', 'Overwrite', 'VersionControl']),
  auto_refresh: z.boolean(),
  retry_threshold: z.number().min(1).max(10),
  hil_enabled: z.boolean(),
});

type FormValues = z.infer<typeof schema>;

const STEPS = ['Source Config', 'Scope', 'Options', 'Review & Start'];

export default function NewMigration() {
  const navigate = useNavigate();
  const [step, setStep] = useState(0);

  const { register, handleSubmit, watch, formState: { errors } } = useForm<FormValues>({
    resolver: zodResolver(schema),
    defaultValues: {
      publish_mode: 'CreateNew',
      auto_refresh: false,
      retry_threshold: 3,
      hil_enabled: true,
    },
  });

  const mutation = useMutation({
    mutationFn: (values: FormValues) => {
      const body: NewMigrationRequest = {
        name: values.name,
        source_platform: values.source_platform,
        source_credentials: { url: values.source_url, api_key: values.source_api_key },
        target_workspace_id: values.target_workspace_id,
        publish_mode: values.publish_mode,
        auto_refresh: values.auto_refresh,
        retry_threshold: values.retry_threshold,
        hil_enabled: values.hil_enabled,
      };
      return createMigration(body);
    },
    onSuccess: (migration) => {
      navigate(`/migration/${migration.id}/execute`);
    },
  });

  const onSubmit = handleSubmit((values) => mutation.mutate(values));

  return (
    <div className="max-w-2xl mx-auto py-10 px-4">
      <h1 className="text-2xl font-bold mb-6">New Migration</h1>

      {/* Stepper */}
      <div className="flex items-center mb-8 gap-2">
        {STEPS.map((label, i) => (
          <React.Fragment key={label}>
            <div className={`flex items-center gap-2 ${i === step ? 'text-blue-600 font-semibold' : 'text-gray-400'}`}>
              <div className={`w-7 h-7 rounded-full flex items-center justify-center text-sm border-2
                ${i < step ? 'bg-blue-600 border-blue-600 text-white' :
                  i === step ? 'border-blue-600 text-blue-600' : 'border-gray-300'}`}>
                {i < step ? '✓' : i + 1}
              </div>
              <span className="text-sm hidden sm:block">{label}</span>
            </div>
            {i < STEPS.length - 1 && <div className="flex-1 h-px bg-gray-200" />}
          </React.Fragment>
        ))}
      </div>

      <form onSubmit={onSubmit} className="space-y-6">
        {step === 0 && (
          <div className="space-y-4">
            <div>
              <label className="block text-sm font-medium mb-1">Migration Name</label>
              <input {...register('name')} className="w-full border rounded px-3 py-2" placeholder="Q4 Sales Reports Migration" />
              {errors.name && <p className="text-red-500 text-xs mt-1">{errors.name.message}</p>}
            </div>
            <div>
              <label className="block text-sm font-medium mb-1">Source Platform</label>
              <select {...register('source_platform')} className="w-full border rounded px-3 py-2">
                <option value="qliksense">QlikSense</option>
                <option value="cognos">IBM Cognos</option>
                <option value="tableau">Tableau</option>
              </select>
            </div>
            <div>
              <label className="block text-sm font-medium mb-1">Source URL</label>
              <input {...register('source_url')} className="w-full border rounded px-3 py-2" placeholder="https://your-qlik-server.com" />
              {errors.source_url && <p className="text-red-500 text-xs mt-1">{errors.source_url.message}</p>}
            </div>
            <div>
              <label className="block text-sm font-medium mb-1">API Key / Token</label>
              <input {...register('source_api_key')} type="password" className="w-full border rounded px-3 py-2" />
              {errors.source_api_key && <p className="text-red-500 text-xs mt-1">{errors.source_api_key.message}</p>}
            </div>
          </div>
        )}

        {step === 1 && (
          <div className="p-8 border-2 border-dashed rounded-lg text-center text-gray-400">
            <p className="text-lg mb-2">Scope selection</p>
            <p className="text-sm">Asset tree will load after connection is verified.</p>
          </div>
        )}

        {step === 2 && (
          <div className="space-y-4">
            <div>
              <label className="block text-sm font-medium mb-1">Target Workspace ID</label>
              <input {...register('target_workspace_id')} className="w-full border rounded px-3 py-2" />
              {errors.target_workspace_id && <p className="text-red-500 text-xs mt-1">{errors.target_workspace_id.message}</p>}
            </div>
            <div>
              <label className="block text-sm font-medium mb-1">Publish Mode</label>
              <div className="space-y-2">
                {(['CreateNew', 'Overwrite', 'VersionControl'] as const).map((mode) => (
                  <label key={mode} className="flex items-center gap-2">
                    <input {...register('publish_mode')} type="radio" value={mode} />
                    <span className="text-sm">{mode}</span>
                  </label>
                ))}
              </div>
            </div>
            <div>
              <label className="block text-sm font-medium mb-1">Max Retries: {watch('retry_threshold')}</label>
              <input {...register('retry_threshold', { valueAsNumber: true })} type="range" min={1} max={10} className="w-full" />
            </div>
            <label className="flex items-center gap-2">
              <input {...register('hil_enabled')} type="checkbox" />
              <span className="text-sm">Enable Human-in-Loop reviews</span>
            </label>
            <label className="flex items-center gap-2">
              <input {...register('auto_refresh')} type="checkbox" />
              <span className="text-sm">Auto-refresh after publish</span>
            </label>
          </div>
        )}

        {step === 3 && (
          <div className="border rounded-lg p-6 bg-gray-50 space-y-3">
            <h3 className="font-semibold">Review Configuration</h3>
            <p className="text-sm"><span className="font-medium">Name:</span> {watch('name')}</p>
            <p className="text-sm"><span className="font-medium">Platform:</span> {watch('source_platform')}</p>
            <p className="text-sm"><span className="font-medium">Workspace:</span> {watch('target_workspace_id')}</p>
            <p className="text-sm"><span className="font-medium">Mode:</span> {watch('publish_mode')}</p>
            {mutation.isError && (
              <div className="bg-red-50 border border-red-200 rounded p-3 text-red-700 text-sm">
                Failed to start migration. Please check your configuration.
              </div>
            )}
          </div>
        )}

        <div className="flex justify-between pt-4">
          <button
            type="button"
            onClick={() => setStep((s) => Math.max(0, s - 1))}
            disabled={step === 0}
            className="px-4 py-2 border rounded disabled:opacity-40"
          >
            Back
          </button>
          {step < STEPS.length - 1 ? (
            <button
              type="button"
              onClick={() => setStep((s) => s + 1)}
              className="px-6 py-2 bg-blue-600 text-white rounded hover:bg-blue-700"
            >
              Next
            </button>
          ) : (
            <button
              type="submit"
              disabled={mutation.isPending}
              className="px-6 py-2 bg-green-600 text-white rounded hover:bg-green-700 disabled:opacity-60"
            >
              {mutation.isPending ? 'Starting…' : 'Confirm & Launch'}
            </button>
          )}
        </div>
      </form>
    </div>
  );
}
