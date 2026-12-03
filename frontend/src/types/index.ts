export type UserRole = "admin" | "analyst" | "auditor";
export type RiskLevel = "LOW" | "MEDIUM" | "HIGH" | "CRITICAL";
export type AlertStatus = "OPEN" | "UNDER_REVIEW" | "CONFIRMED_FRAUD" | "FALSE_POSITIVE" | "RESOLVED";

export interface UserSummary {
  id: number;
  email: string;
  full_name: string;
  role: UserRole;
  is_active: boolean;
  is_demo: boolean;
  theme_preference: "light" | "dark";
  created_at: string;
  last_login_at: string | null;
}

export interface TokenResponse {
  access_token: string;
  token_type: string;
  expires_in_minutes: number;
  demo_session_id?: string | null;
  user: UserSummary;
}

export interface RiskFactor {
  id?: number;
  rule_code: string;
  factor_name: string;
  points: number;
  evidence: string;
}

export interface RiskAssessment {
  risk_score: number;
  risk_level: RiskLevel;
  rule_version: string;
  is_flagged: boolean;
  ml_anomaly_score: number;
  ml_is_anomaly: boolean;
  recommended_action: string;
  explanation_summary: string;
  evaluated_at: string;
  factors: RiskFactor[];
}

export interface TransactionItem {
  id: number;
  transaction_ref: string;
  customer_id: number;
  customer_code: string;
  customer_name: string;
  account_number_masked: string;
  amount: string;
  currency: string;
  transaction_type: string;
  channel: string;
  merchant_name: string;
  merchant_category: string;
  city: string;
  country: string;
  device_id: string;
  status: string;
  occurred_at: string;
  is_simulated: boolean;
  risk_score: number;
  risk_level: RiskLevel;
  is_flagged: boolean;
  ml_is_anomaly: boolean;
  alert_status: AlertStatus | null;
  alert_id: number | null;
}

export interface TransactionDetail extends Omit<TransactionItem, "risk_score" | "risk_level" | "is_flagged" | "ml_is_anomaly" | "alert_status" | "alert_id"> {
  customer_city: string;
  customer_segment: string;
  latitude: string;
  longitude: string;
  risk_assessment: RiskAssessment;
  customer_avg_amount: string;
  customer_tx_count_before: number;
  related_transactions: TransactionItem[];
  alert: {
    id: number;
    alert_ref: string;
    status: AlertStatus;
    risk_score: number;
    risk_level: RiskLevel;
    resolution_reason: string | null;
    created_at: string;
  } | null;
}

export interface FraudAlertItem {
  id: number;
  alert_ref: string;
  transaction_id: number;
  transaction_ref: string;
  customer_id: number;
  customer_code: string;
  customer_name: string;
  amount: string;
  currency: string;
  channel: string;
  city: string;
  occurred_at: string;
  risk_score: number;
  risk_level: RiskLevel;
  status: AlertStatus;
  assigned_to_user_id: number | null;
  assigned_to_name: string | null;
  resolution_reason: string | null;
  created_at: string;
  updated_at: string;
}

export interface InvestigationNote {
  id: number;
  alert_id: number;
  author_user_id: number | null;
  author_name: string | null;
  author_email: string | null;
  note_text: string;
  created_at: string;
}

export interface FraudAlertDetail extends FraudAlertItem {
  explanation_summary: string;
  recommended_action: string;
  ml_anomaly_score: number;
  ml_is_anomaly: boolean;
  factors: RiskFactor[];
  notes: InvestigationNote[];
}

export interface CustomerItem {
  id: number;
  customer_code: string;
  full_name: string;
  email: string;
  phone_masked: string;
  city: string;
  country: string;
  segment: string;
  risk_tier: RiskLevel;
  typical_monthly_income: string;
  created_at: string;
}

export interface CustomerRiskProfile {
  customer: CustomerItem;
  accounts: {
    id: number;
    account_number_masked: string;
    account_type: string;
    balance: string;
    currency: string;
    status: string;
  }[];
  total_transactions: number;
  total_spend: string;
  average_transaction_amount: string;
  max_transaction_amount: string;
  flagged_transactions: number;
  open_alerts: number;
  confirmed_fraud_count: number;
  frequently_used_devices: { device_id: string; count: number; is_known: boolean }[];
  common_locations: { location: string; count: number }[];
  channel_breakdown: { channel: string; count: number }[];
  recent_alerts: {
    id: number;
    alert_ref: string;
    risk_score: number;
    risk_level: RiskLevel;
    status: AlertStatus;
    created_at: string;
  }[];
  recent_transactions: {
    id: number;
    transaction_ref: string;
    amount: string;
    channel: string;
    merchant_name: string;
    city: string;
    status: string;
    occurred_at: string;
    risk_score: number;
    risk_level: RiskLevel;
  }[];
  last_transaction_at: string | null;
}

export interface DashboardSummary {
  total_transactions: number;
  total_transaction_value: string;
  flagged_transactions: number;
  high_risk_transactions: number;
  critical_risk_transactions: number;
  open_fraud_alerts: number;
  under_review_alerts: number;
  confirmed_synthetic_fraud_cases: number;
  false_positive_cases: number;
  flagged_transaction_value: string;
  alert_threshold: number;
  disclaimer: string;
}

export interface ModelPerformance {
  model_name: string;
  dataset_label: string;
  total_samples: number;
  train_samples: number;
  test_samples: number;
  fraud_rate_percent: number;
  isolation_forest_metrics: Record<string, number>;
  rule_engine_metrics: Record<string, number>;
  confusion_matrix: { tp: number; fp: number; tn: number; fn: number };
  rule_confusion_matrix: { tp: number; fp: number; tn: number; fn: number };
  feature_names: string[];
  model_limitations: string[];
  why_isolation_forest: string;
  evaluated_at: string;
}

export interface RiskRuleItem {
  id: number;
  rule_code: string;
  name: string;
  description: string;
  weight: number;
  threshold_config: Record<string, unknown>;
  is_enabled: boolean;
  version_tag: string;
  updated_at: string;
}

export interface AuditLogItem {
  id: number;
  user_id: number | null;
  user_email: string | null;
  user_role: string | null;
  action: string;
  resource_type: string;
  resource_id: string | null;
  previous_value: string | null;
  updated_value: string | null;
  ip_address: string | null;
  details: string | null;
  created_at: string;
}
