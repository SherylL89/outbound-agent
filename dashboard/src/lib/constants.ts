import {
  LayoutDashboard,
  Users,
  Inbox,
  Mail,
  FlaskConical,
  BarChart3,
  Settings,
  type LucideIcon,
} from "lucide-react";

export interface NavItem {
  label: string;
  href: string;
  icon: LucideIcon;
}

export const CRM_NAV: NavItem[] = [
  { label: "Pipeline", href: "/", icon: LayoutDashboard },
  { label: "Contacts", href: "/contacts", icon: Users },
  { label: "Inbox", href: "/inbox", icon: Inbox },
  { label: "Templates", href: "/templates", icon: Mail },
];

export const DEV_TOOLS_NAV: NavItem[] = [
  { label: "Simulator", href: "/simulator", icon: FlaskConical },
  { label: "Evaluations", href: "/evals", icon: BarChart3 },
  { label: "Deploy", href: "/deploy", icon: Settings },
];

// Workflow stages in order
export const WORKFLOW_STAGES = [
  "sourced",
  "outreach_sent",
  "replied",
  "negotiating",
  "meeting",
  "contracting",
  "closed_won",
  "closed_lost",
] as const;

export type WorkflowStage = (typeof WORKFLOW_STAGES)[number];

export const WORKFLOW_STAGE_LABELS: Record<string, string> = {
  sourced: "Sourced",
  outreach_sent: "Outreach Sent",
  replied: "Replied",
  negotiating: "Negotiating",
  meeting: "Meeting",
  contracting: "Contracting",
  closed_won: "Closed Won",
  closed_lost: "Closed Lost",
};

export const WORKFLOW_STAGE_COLORS: Record<string, string> = {
  sourced: "bg-slate-100 text-slate-700",
  outreach_sent: "bg-blue-100 text-blue-800",
  replied: "bg-emerald-100 text-emerald-800",
  negotiating: "bg-purple-100 text-purple-800",
  meeting: "bg-indigo-100 text-indigo-800",
  contracting: "bg-orange-100 text-orange-800",
  closed_won: "bg-lime-100 text-lime-800",
  closed_lost: "bg-gray-100 text-gray-600",
};

export const WORKFLOW_STAGE_DOT_COLORS: Record<string, string> = {
  sourced: "bg-slate-400",
  outreach_sent: "bg-blue-500",
  replied: "bg-emerald-500",
  negotiating: "bg-purple-500",
  meeting: "bg-indigo-500",
  contracting: "bg-orange-500",
  closed_won: "bg-lime-500",
  closed_lost: "bg-gray-400",
};

// Legacy aliases
export const CRM_STAGES = WORKFLOW_STAGES;
export type CrmStage = WorkflowStage;
export const CRM_STAGE_LABELS = WORKFLOW_STAGE_LABELS;
export const CRM_STAGE_COLORS = WORKFLOW_STAGE_COLORS;
export const CRM_STAGE_DOT_COLORS = WORKFLOW_STAGE_DOT_COLORS;
export const STAGE_COLORS: Record<string, string> = WORKFLOW_STAGE_COLORS;

export const STATUS_COLORS: Record<string, string> = {
  pending: "bg-amber-50 text-amber-700 border-amber-200",
  approved: "bg-emerald-50 text-emerald-700 border-emerald-200",
  sent: "bg-blue-50 text-blue-700 border-blue-200",
  stale: "bg-red-50 text-red-700 border-red-200",
  uncertain: "bg-orange-50 text-orange-700 border-orange-200",
};

export const NEGOTIATION_COLORS: Record<string, string> = {
  open: "bg-blue-500",
  quote_received: "bg-amber-500",
  counter_sent: "bg-orange-500",
  revised_received: "bg-purple-500",
  agreed: "bg-emerald-500",
  escalated: "bg-red-500",
  closed: "bg-muted-foreground",
};

export const CONTRACT_STATES = ["draft", "sent", "viewed", "signed", "verified"] as const;
