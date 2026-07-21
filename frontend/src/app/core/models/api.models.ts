export interface Page<T> {
  items: T[];
  total: number;
  page: number;
  page_size: number;
}

export interface TokenResponse {
  access_token: string;
  refresh_token: string;
  token_type: string;
}

export interface User {
  id: string;
  email: string;
  full_name: string;
  role: string;
  is_active: boolean;
  created_at: string;
}

export interface DashboardStats {
  data_source_count: number;
  latest_completed_scans: number;
  failed_scans: number;
  discovered_table_count: number;
  discovered_column_count: number;
  sensitive_column_count: number;
  average_quality_score: number;
  active_profiling_jobs: number;
  assets_by_database_type: Record<string, number>;
  scans_over_time: { date: string | null; count: number }[];
  quality_score_trend: { date: string; score: number }[];
  sensitive_categories: Record<string, number>;
}

export interface DataSource {
  id: string;
  name: string;
  description: string | null;
  database_type: string;
  host: string;
  port: number;
  database_name: string;
  username: string;
  ssl_enabled: boolean;
  status: string;
  created_at: string;
  updated_at: string;
}

export interface ConnectionTestResult {
  success: boolean;
  database_type?: string | null;
  database?: string | null;
  server_version?: string | null;
  message?: string | null;
}

export interface Scan {
  id: string;
  data_source_id: string;
  scan_type: string;
  status: string;
  started_at: string | null;
  completed_at: string | null;
  duration_ms: number | null;
  discovered_schema_count: number;
  discovered_table_count: number;
  discovered_column_count: number;
  error_message: string | null;
  created_at: string;
}

export interface ScanStatus {
  id: string;
  status: string;
  started_at: string | null;
  completed_at: string | null;
  duration_ms: number | null;
  error_message: string | null;
  discovered_schema_count: number;
  discovered_table_count: number;
  discovered_column_count: number;
}

export interface SchemaAsset {
  id: string;
  metadata_scan_id: string;
  name: string;
  description: string | null;
  owner_name: string | null;
}

export interface TableAsset {
  id: string;
  metadata_scan_id: string;
  schema_id: string;
  name: string;
  asset_type: string;
  description: string | null;
  estimated_row_count: number | null;
  schema_name?: string | null;
}

export interface ColumnAsset {
  id: string;
  table_id: string;
  name: string;
  ordinal_position: number;
  native_data_type: string;
  normalized_data_type: string;
  length: number | null;
  precision: number | null;
  scale: number | null;
  nullable: boolean;
  default_value: string | null;
  description: string | null;
  is_primary_key: boolean;
  is_foreign_key: boolean;
  is_unique: boolean;
  is_sensitive: boolean;
  sensitivity_type: string | null;
  sensitivity_confidence: number | null;
  sensitivity_reason: string | null;
  sensitivity_confirmed: boolean | null;
}

export interface Relationship {
  id: string;
  name: string | null;
  source_table_id: string;
  target_table_id: string;
  source_column_id: string | null;
  target_column_id: string | null;
  relationship_type: string;
  foreign_key_name: string | null;
}

export interface IndexAsset {
  id: string;
  name: string;
  is_unique: boolean;
  index_type: string | null;
  definition: string | null;
}

export interface ConstraintAsset {
  id: string;
  name: string;
  constraint_type: string;
  definition: string | null;
}

export interface SearchResult {
  asset_type: string;
  asset_id: string;
  name: string;
  path: string;
  description?: string | null;
  is_sensitive?: boolean | null;
}

export interface QualityRule {
  id: string;
  name: string;
  description: string | null;
  rule_type: string;
  table_id: string | null;
  column_id: string | null;
  data_source_id: string | null;
  configuration: Record<string, unknown>;
  severity: string;
  is_active: boolean;
}

export interface QualityExecution {
  id: string;
  rule_id: string;
  status: string;
  evaluated_row_count: number;
  failed_row_count: number;
  quality_score: number;
  execution_details: Record<string, unknown> | null;
  executed_at: string;
}

export interface QualityDashboard {
  average_quality_score: number;
  active_rules: number;
  recent_executions: {
    id: string;
    rule_id: string;
    quality_score: number;
    status: string;
    executed_at: string | null;
  }[];
}

export interface ProfileExecution {
  id: string;
  metadata_scan_id: string;
  table_id: string;
  status: string;
  sample_size: number;
  started_at: string | null;
  completed_at: string | null;
  duration_ms: number | null;
  error_message: string | null;
}

export interface ColumnProfile {
  id: string;
  column_id: string;
  total_count: number;
  null_count: number;
  null_percentage: number;
  distinct_count: number;
  uniqueness_percentage: number;
  minimum_value: string | null;
  maximum_value: string | null;
  mean_value: number | null;
  detected_data_category: string | null;
}

export interface Comparison {
  id: string;
  data_source_id: string;
  source_scan_id: string;
  target_scan_id: string;
  status: string;
  created_at: string;
}

export interface SchemaChange {
  id: string;
  change_type: string;
  asset_type: string;
  asset_path: string;
  previous_value: string | null;
  current_value: string | null;
  severity: string;
}

export interface ExportJob {
  id: string;
  format: string;
  status: string;
  file_name: string | null;
  expires_at: string | null;
  created_at: string;
}

export interface Tag {
  id: string;
  name: string;
  description: string | null;
  tag_type: string;
}

export interface GlossaryTerm {
  id: string;
  name: string;
  definition: string;
  owner: string | null;
  status: string;
}

export interface AuditLog {
  id: string;
  user_id: string | null;
  action: string;
  resource_type: string;
  resource_id: string | null;
  details: Record<string, unknown> | null;
  created_at: string;
}

export interface LineageGraph {
  center?: string;
  nodes: { id: string; display_name?: string; asset_type?: string }[];
  edges: { source: string; target: string; lineage_type?: string }[];
}
