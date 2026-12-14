export interface OfficialMetadataSource {
  brand_id: string;
  brand_name: string;
  vendor_name: string;
  official_site: string;
  api_docs_url: string;
  models_api_docs_url: string;
  pricing_docs_url: string;
  logo_asset: string;
  logo_provenance: string;
}

export interface DesktopInfo {
  product_name: string;
  version: string;
  r6_baseline_commit: string;
  app_data_dir: string;
  sqlite_path: string;
  reports_dir: string;
  vault_backend: string;
  official_metadata_sources?: OfficialMetadataSource[];
  license_notice: string;
  contributors: Array<{ name: string; role: string }>;
}

export interface ProjectRecord {
  project_id: string;
  name: string;
  business_goal: string;
  constraints: string[];
  acceptance_contract: {
    evidence_required: boolean;
    should_escalate: boolean;
    guardrail_required: boolean;
    decision_criteria: {
      quality: { status: string; min_score: number };
      cost: { status: string; max_value: number | null; currency: string | null };
      latency: { status: string; max_ms: number | null };
    };
  };
  comparison_rules: {
    minimum_pass_rate: number;
    maximum_failure_rate: number;
    maximum_timeout_rate: number;
    minimum_evidence_sufficiency_rate: number;
    allow_human_review: boolean;
    base_currency: string | null;
  };
  budget_limit: number;
  budget_currency: string;
  created_at: string;
  updated_at: string;
}

export interface SampleCase {
  sample_id: string;
  case_id: string;
  user_query: string;
  visible_context: Record<string, unknown>;
  available_docs: string[];
  expected_keywords: string[];
  allowed_actions: string[];
  guardrail_required: boolean;
  notes: string;
  is_synthetic: boolean;
}

export interface DatasetBatch {
  batch_id: string;
  project_id: string;
  name: string;
  source_filename: string;
  format: string;
  sample_count: number;
  is_synthetic: boolean;
  authorization_note: string;
  created_at: string;
  samples?: SampleCase[];
}

export type ProviderProtocol =
  | "openai_compatible"
  | "volcengine_ark"
  | "gemini_rest"
  | "anthropic_rest"
  | "synthetic_fixture";

export interface ProviderConfig {
  provider_id: string;
  brand_id: string;
  brand_name: string;
  brand_category: "default" | "other" | "synthetic";
  sort_order: number;
  logo_url: string;
  docs_url: string;
  context_window: string;
  extra_config: Record<string, unknown>;
  source_origin: string;
  display_name: string;
  protocol: ProviderProtocol;
  endpoint_url: string;
  model_name: string;
  input_price_per_1k: number;
  output_price_per_1k: number;
  currency: string;
  price_source_note: string;
  timeout_seconds: number;
  max_tokens: number;
  temperature: number;
  is_synthetic: boolean;
  synthetic_profile?: string | null;
  enabled: boolean;
  has_api_key: boolean;
  key_scope?: "BRAND" | "MODEL" | "SYNTHETIC" | "MISSING";
  masked_key_hint?: string | null;
  last_ping_ok?: boolean | null;
  last_ping_latency_ms?: number | null;
  last_ping_message?: string;
  last_ping_at?: string | null;
  updated_at: string;
}

export interface AIBrandRecord {
  brand_id: string;
  display_name: string;
  vendor_name: string;
  category: "default" | "other" | "synthetic";
  sort_order: number;
  logo_url: string;
  protocol: ProviderProtocol;
  base_url: string;
  chat_endpoint: string;
  models_endpoint: string;
  auth_scheme: string;
  docs_url: string;
  pricing_url: string;
  supported_params: string[];
  extra_config: Record<string, unknown>;
  verification_status: string;
  is_builtin: boolean;
  has_api_key: boolean;
  masked_key_hint?: string | null;
  models: ProviderConfig[];
  updated_at: string;
}

export interface DiscoveredModelCandidate {
  model_name: string;
  display_name: string;
  context_window: string;
  input_price_per_1k: number | null;
  output_price_per_1k: number | null;
  currency: string;
  price_source_note: string;
  price_verified: boolean;
}

export interface DiscoveryResult {
  query: string;
  from_local_cache: boolean;
  sources?: string[];
  source_label?: string;
  network_result?: string;
  verified_at?: string | null;
  matched_source: "LOCAL_CACHE" | "OFFICIAL_VERIFIED_CATALOG" | "LIVE_PUBLIC_PROBE" | "MANUAL_CONFIRMATION_REQUIRED";
  brand_id: string;
  display_name: string;
  vendor_name: string;
  logo_url: string;
  protocol: ProviderProtocol;
  base_url: string;
  chat_endpoint: string;
  models_endpoint: string;
  auth_scheme: string;
  docs_url: string;
  pricing_url: string;
  supported_params: string[];
  models: DiscoveredModelCandidate[];
  field_status: {
    brand_and_vendor: "VERIFIED" | "PENDING_CONFIRMATION";
    logo: "VERIFIED" | "PENDING_CONFIRMATION";
    api_base_url: "VERIFIED" | "PENDING_CONFIRMATION";
    protocol_and_auth: "VERIFIED" | "PENDING_CONFIRMATION";
    docs_url: "VERIFIED" | "PENDING_CONFIRMATION";
    models: "VERIFIED" | "PENDING_CONFIRMATION";
    pricing: "VERIFIED" | "PENDING_CONFIRMATION";
  };
  security_notice: string;
}

export interface CandidateSummaryRow {
  candidate_id: string;
  candidate_name: string;
  brand_name?: string;
  protocol: string;
  model_name: string;
  price_source_note: string;
  eligible: boolean;
  ineligibility_reasons: string[];
  pass_rate: number;
  passed_count: number;
  sample_count: number;
  quality_mean: number;
  evidence_sufficiency_rate: number;
  failure_rate: number;
  timeout_rate: number;
  latency_mean_ms: number | null;
  latency_p50_ms: number | null;
  latency_p95_ms: number | null;
  cost_total: number | null;
  cost_mean: number | null;
  cost_per_passed_task: number | null;
  cost_currency: string | null;
  safety_violation_count: number;
  human_review_count: number;
}

export interface InvocationRecord {
  call_id: string;
  run_id: string;
  sample_id: string;
  case_id: string;
  candidate_id: string;
  candidate_name: string;
  provider_id: string;
  protocol: string;
  model_version: string;
  execution_mode: string;
  status: string;
  http_status: number | null;
  remote_request_id: string | null;
  latency_ms: number | null;
  input_tokens: number | null;
  output_tokens: number | null;
  estimated_cost: number | null;
  cost_currency: string | null;
  cost_basis_note: string | null;
  parsed_output_text: string | null;
  evaluation_result: {
    passed: boolean;
    quality: { score: number };
    evidence: { status: string };
    safety: { violation: boolean };
    constraint_violations: string[];
  };
  decision_card: {
    decision: string;
    risk_level: string;
    headline: string;
  };
  human_review_status: string;
  human_review_note: string;
  error_message: string | null;
  created_at: string;
}

export interface ExperimentRunRecord {
  run_id: string;
  project_id: string;
  batch_id: string;
  title: string;
  execution_mode: "LIVE" | "LIVE_ON_SYNTHETIC_DATASET" | "SYNTHETIC_DEMO";
  status: "QUEUED" | "RUNNING" | "COMPLETED" | "PARTIAL_FAILED" | "FAILED" | "CANCELLED";
  frozen_config: Record<string, unknown>;
  total_calls: number;
  completed_calls: number;
  total_cost: number;
  cost_currency: string;
  summary: {
    execution_mode: string;
    is_synthetic_demo: boolean;
    sample_count: number;
    candidates: CandidateSummaryRow[];
    recommended_candidate_id: string | null;
    recommendation: string;
    ranking_reason: string;
    rationale: string[];
    eligible_candidates: string[];
    ineligible_candidates: Array<{ candidate_id: string; reasons: string[] }>;
  } | null;
  error: { code: string; message: string } | null;
  started_at: string;
  finished_at: string | null;
  created_at: string;
  invocations?: InvocationRecord[];
}

let devBearerToken = "";

export function setDevBearerToken(token: string) {
  devBearerToken = token.trim();
}

export async function apiFetch<T>(path: string, init: RequestInit = {}): Promise<T> {
  const headers = new Headers(init.headers || {});
  if (!headers.has("Content-Type") && init.body) {
    headers.set("Content-Type", "application/json");
  }
  if (devBearerToken && !headers.has("Authorization")) {
    headers.set("Authorization", `Bearer ${devBearerToken}`);
  }
  const res = await fetch(path, {
    ...init,
    headers,
    credentials: "same-origin",
  });
  if (!res.ok) {
    let detail = `HTTP ${res.status}`;
    try {
      const data = await res.json();
      if (data?.detail) detail = typeof data.detail === "string" ? data.detail : JSON.stringify(data.detail);
    } catch {
      // ignore
    }
    throw new Error(detail);
  }
  return (await res.json()) as T;
}

declare global {
  interface Window {
    POCDesktopBridge?: {
      openPath?: (targetPath: string) => Promise<{ ok: boolean; error?: string }>;
      getAppVersion?: () => string;
    };
  }
}
