import axios from 'axios';
import type { Migration, NewMigrationRequest, HILReview, MigrationSummary } from '../types';

const api = axios.create({
  baseURL: import.meta.env.VITE_API_URL || 'http://localhost:8000/api',
  headers: { 'Content-Type': 'application/json' },
});

api.interceptors.request.use((config) => {
  const token = localStorage.getItem('auth_token');
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

// Migrations
export const getMigrations = () =>
  api.get<Migration[]>('/migrations').then((r) => r.data);

export const getMigration = (id: string) =>
  api.get<Migration>(`/migrations/${id}`).then((r) => r.data);

export const createMigration = (body: NewMigrationRequest) =>
  api.post<Migration>('/migrations', body).then((r) => r.data);

export const cancelMigration = (id: string) =>
  api.post(`/migrations/${id}/cancel`).then((r) => r.data);

// HIL Reviews
export const getHILReviews = (migrationId: string) =>
  api.get<HILReview[]>(`/migrations/${migrationId}/hil-reviews`).then((r) => r.data);

export const submitHILDecision = (
  migrationId: string,
  reviewId: string,
  decision: { decision: string; rationale: string; edited_dax?: string; reviewer_email?: string }
) =>
  api.post(`/migrations/${migrationId}/hil-reviews/${reviewId}/decide`, decision).then((r) => r.data);

export const batchApproveHIL = (migrationId: string, reviewIds: string[]) =>
  api.post(`/migrations/${migrationId}/hil-reviews/batch-approve`, reviewIds).then((r) => r.data);

// Exports
export const exportMigrationJson = (id: string) =>
  api.get<MigrationSummary>(`/export/${id}/json`).then((r) => r.data);

export const downloadExport = (id: string, format: 'csv' | 'excel') => {
  const url = `${api.defaults.baseURL}/export/${id}/${format}`;
  window.open(url, '_blank');
};

export default api;
