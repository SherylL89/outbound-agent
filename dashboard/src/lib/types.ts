import type { WorkflowStage } from "./constants";

// Backend model types

export interface Creator {
  id: string;
  name: string;
  email: string;
  batch: string;
  stage: string;
  workflow_stage?: WorkflowStage | null;
  paused: number;
  roster: number;
  last_inbound: string | null;
  sent_count: number;
  last_sent: string | null;
  next_due: string | null;
  gmail_thread: string | null;
  next_action: string;
  owner: string | null;
}

export interface Action {
  id: string;
  creator: string;
  kind: string;
  version: number;
  payload: string;
  hash: string;
  status: string;
  based_on: string | null;
  approved_by: string | null;
  approved_at: string | null;
  external_id: string | null;
  created_at: string;
  slack_ts: string | null;
}

export interface Milestone {
  creator: string;
  scope: string;
  name: string;
  status: string;
  evidence: string;
}

export interface Summary {
  creator_count: number;
  stages: Record<string, number>;
  pending_decisions: Array<{
    id: string;
    creator: string;
    kind: string;
    status: string;
  }>;
  milestones: Milestone[];
  next_actions: Array<{
    creator: string;
    action: string;
    due: string | null;
  }>;
}

export interface Negotiation {
  id: string;
  creator: string;
  status: string;
  budget_limit: number | null;
  budget_currency: string;
  auto_approve_pct: number;
  escalation_pct: number;
  created_at: string;
  updated_at: string;
  rounds?: NegotiationRound[];
}

export interface NegotiationRound {
  id: string;
  negotiation: string;
  seq: number;
  state: string;
  amount: number;
  currency: string;
  actor: string;
  notes: string | null;
  evidence: string | null;
  created_at: string;
}

export interface Meeting {
  id: string;
  creator: string;
  status: string;
  proposed_at: string;
  slots?: string[];
  confirmed_slot: string | null;
  completed_at: string | null;
  outcome: string | null;
  pricing_discussed: number;
  reschedule_count: number;
  cancelled_at: string | null;
}

export interface Contract {
  id: string;
  creator: string;
  kind: "nda" | "contract";
  status: string;
  template_id: string | null;
  amount: number | null;
  currency: string;
  terms: string | null;
  sent_at: string | null;
  viewed_at: string | null;
  signed_at: string | null;
  verified_at: string | null;
  nudge_count: number;
  created_at: string;
}

export interface Template {
  id: string;
  name: string;
  kind: string;
  subject: string;
  body: string;
  required: string[];
  optional: string[];
  client: string;
  fingerprint: string;
}

export interface SimulationConfig {
  campaign_id?: string;
  num_creators: number;
  budget_per_creator: number;
  seed: number;
  temporal?: boolean;
  duration_days?: number;
}

export interface SimulationResult {
  campaign_id: string;
  summary: {
    num_creators: number;
    budget_per_creator: number;
    stage_distribution: Record<string, number>;
    reply_type_distribution: Record<string, number>;
    negotiation_outcomes: Record<string, number>;
    meetings_scheduled: number;
    contracts_sent: number;
    contracts_signed: number;
    total_agreed_spend: number;
    avg_agreed_rate: number;
    temporal?: {
      duration_days: number;
      total_events: number;
      active_days: number;
      peak_day: string | null;
    };
  };
  eval_data: Record<string, unknown[]>;
}

export interface EvalTrackResult {
  track: string;
  pass_rate: number;
  threshold: number;
  passed: boolean;
  total: number;
  correct: number;
}

export interface EvalReport {
  passed: boolean;
  summary: Record<string, EvalTrackResult>;
}
