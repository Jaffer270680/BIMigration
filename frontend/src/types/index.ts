export type SourcePlatform = 'qliksense' | 'cognos' | 'tableau';
export type MigrationStatus = 'pending' | 'running' | 'completed' | 'failed' | 'cancelled';
export type AssetComplexity = 'Low' | 'Medium' | 'High' | 'Unsupported';
export type AssetStatus = 'pending' | 'in_progress' | 'verified' | 'warning' | 'failed' | 'published' | 'escalated';

export interface Migration {
  id: string;
  name: string;
  source_platform: SourcePlatform;
  status: MigrationStatus;
  created_at: string;
  updated_at?: string;
  state?: MigrationState;
}

export interface AssetInventoryItem {
  id: string;
  name: string;
  type: string;
  owner: string;
  last_modified: string;
  complexity: AssetComplexity;
  visualisation_types: string[];
  data_sources: string[];
  calculated_fields: CalcField[];
}

export interface CalcField {
  name: string;
  expression: string;
}

export interface MigrationTask {
  task_id: string;
  asset_id: string;
  asset_name: string;
  strategy: string;
  complexity: AssetComplexity;
  classification: string;
  estimated_duration_minutes: number;
  dependencies: string[];
  status: AssetStatus;
}

export interface VerificationScores {
  schema_fidelity: number;
  dax_correctness: number;
  visual_parity: number;
  data_accuracy: number;
  performance: number;
  composite_score: number;
  pass_threshold_met: boolean;
}

export interface HILReview {
  id: string;
  asset_id: string;
  trigger_reason: string;
  llm_explanation: string;
  recommended_action: string;
  status: 'pending' | 'resolved';
  sla_deadline: string;
  source_expression: string;
  generated_dax: string;
  created_at: string;
  reviewer_decision?: string;
}

export interface PublishResult {
  asset_id: string;
  workspace_id: string;
  report_id: string;
  dataset_id: string;
  publish_url: string;
  refresh_status: string;
  published_at: string;
}

export interface MigrationSummary {
  migration_id: string;
  migration_name: string;
  source_platform: SourcePlatform;
  totals: {
    assessed: number;
    planned: number;
    executed: number;
    verified: number;
    published: number;
  };
  verification_summary: {
    pass: number;
    pass_pct: number;
    warning: number;
    warning_pct: number;
    fail: number;
    fail_pct: number;
    average_score: number;
  };
  per_asset_table: PerAssetRow[];
  handled_scenarios: string[];
  unhandled_scenarios: UnhandledScenario[];
  remediation_summary: { total_actions: number; actions_by_type: Record<string, number> };
  time_metrics: { start: string; end: string; total_eta_minutes: number };
  generated_at: string;
}

export interface PerAssetRow {
  source_name: string;
  type: string;
  strategy: string;
  score: number;
  status: AssetStatus;
  publish_url: string;
}

export interface UnhandledScenario {
  asset_name: string;
  type: string;
  reason: string;
}

export interface MigrationState {
  asset_inventory: AssetInventoryItem[];
  migration_plan: MigrationTask[];
  verification_scores: Record<string, VerificationScores>;
  hil_queue: HILReview[];
  publish_results: PublishResult[];
  migration_summary?: MigrationSummary;
  events: AgentEvent[];
}

export interface AgentEvent {
  migration_id: string;
  agent: string;
  event: string;
  data: Record<string, unknown>;
  timestamp: string;
}

export interface NewMigrationRequest {
  name: string;
  source_platform: SourcePlatform;
  source_credentials: Record<string, string>;
  target_workspace_id: string;
  publish_mode: 'CreateNew' | 'Overwrite' | 'VersionControl';
  auto_refresh: boolean;
  retry_threshold: number;
  hil_enabled: boolean;
}
