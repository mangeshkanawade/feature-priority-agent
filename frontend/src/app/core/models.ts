export interface ScoreComponent {
  weight: number;
  sub_score: number;
}

export interface ScoreBreakdown {
  request_count: ScoreComponent;
  customer_revenue: ScoreComponent;
  business_impact: ScoreComponent;
  customer_sentiment: ScoreComponent;
  development_effort: ScoreComponent;
}

export type FeatureStatus = 'Backlog' | 'Planned' | 'In Progress' | 'Shipped' | "Won't Do";

export interface Feature {
  id: number;
  name: string;
  category: string | null;
  business_goal: string | null;
  customer_intent: string | null;
  complexity: string | null;
  complexity_reasoning: string | null;
  status: FeatureStatus;
  delivered_at: string | null;
  business_impact_score: number | null;
  business_impact_reasoning: string | null;
  sentiment_score: number | null;
  request_count: number;
  enterprise_customer_count: number;
  total_annual_contract_value: number;
  priority_score: number | null;
  score_breakdown: ScoreBreakdown | null;
  recommendation: string | null;
  created_at: string;
  source_channels: string[];
}

export interface RawRequest {
  id: number;
  source: string;
  raw_text: string;
  normalized_text: string | null;
  customer_id: number | null;
  feature_id: number | null;
  created_at: string;
}

export interface FeatureDetail extends Feature {
  raw_requests: RawRequest[];
}

export interface ManualRequestInput {
  source?: string;
  raw_text: string;
  customer_name?: string;
  account_tier?: string;
  annual_contract_value?: number;
}

export interface CustomerFeatureLink {
  id: number;
  name: string;
  priority_score: number | null;
}

export interface CustomerDetail {
  id: number;
  name: string;
  account_tier: string;
  annual_contract_value: number;
  request_count: number;
  features: CustomerFeatureLink[];
}

export interface RoadmapItem {
  sprint_number: number;
  sprint_name: string;
  feature: Feature;
}

export interface Roadmap {
  id: number;
  summary: string | null;
  created_at: string;
  items: RoadmapItem[];
}

export interface RecommendedFeature {
  id: number;
  name: string;
  category: string | null;
  priority_score: number | null;
}

export interface DashboardSummary {
  total_requests: number;
  unique_features: number;
  duplicate_requests: number;
  unprocessed_requests: number;
  high_priority_features: number;
  low_effort_high_value_features: number;
  enterprise_requests: number;
  recommended_next_sprint: RecommendedFeature[];
  last_run_at: string | null;
  roadmap_summary: string | null;
}

export interface PipelineRunResult {
  features_processed: number;
  features: Feature[];
}

export interface AuthUser {
  id: number;
  email: string;
  full_name: string | null;
}

export interface AuthResponse {
  access_token: string;
  token_type: string;
  user: AuthUser;
}

export interface LoginInput {
  email: string;
  password: string;
}

export interface RegisterInput {
  email: string;
  password: string;
  full_name: string;
}

export interface CustomerUpdateInput {
  name?: string;
  account_tier?: string;
  annual_contract_value?: number;
}

export interface CustomerCreateInput {
  name: string;
  account_tier: string;
  annual_contract_value: number;
}

export type IntegrationProvider = 'Jira' | 'Azure DevOps';

export interface IntegrationOut {
  id: number;
  provider: IntegrationProvider;
  base_url: string;
  project_key: string;
  last_synced_at: string | null;
  created_at: string;
}

export interface JiraConnectInput {
  base_url: string;
  email: string;
  api_token: string;
  project_key: string;
}

export interface AdoConnectInput {
  org_url: string;
  project: string;
  personal_access_token: string;
}

export interface SyncResult {
  inserted: number;
  skipped_duplicates: number;
}

export interface PipelineRunSummary {
  id: number;
  run_at: string;
  total_requests: number;
  features_processed: number;
  roadmap_summary: string | null;
}

export interface FeatureSnapshot {
  name: string;
  category: string | null;
  complexity: string | null;
  priority_score: number | null;
}

export interface PipelineRunDetail extends PipelineRunSummary {
  feature_snapshot: FeatureSnapshot[];
}

export interface HealthStatus {
  status: string;
  database: 'ok' | 'error';
  anthropic: 'ok' | 'error';
}
