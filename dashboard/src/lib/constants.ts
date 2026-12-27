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

// CRM pipeline stages in order
export const CRM_STAGES = [
  "outreach",
  "reply_received",
  "review_needed",
  "negotiating",
  "meeting_scheduled",
  "contract_pending",
  "closed_won",
  "closed_lost",
] as const;

export type CrmStage = (typeof CRM_STAGES)[number];

export const CRM_STAGE_LABELS: Record<string, string> = {
  outreach: "Outreach",
  reply_received: "Reply Received",
  review_needed: "Review Needed",
  negotiating: "Negotiating",
  meeting_scheduled: "Meeting Scheduled",
  contract_pending: "Contract Pending",
  closed_won: "Closed Won",
  closed_lost: "Closed Lost",
};

export const CRM_STAGE_COLORS: Record<string, string> = {
  outreach: "bg-blue-100 text-blue-800",
  reply_received: "bg-emerald-100 text-emerald-800",
  review_needed: "bg-amber-100 text-amber-800",
  negotiating: "bg-purple-100 text-purple-800",
  meeting_scheduled: "bg-indigo-100 text-indigo-800",
  contract_pending: "bg-orange-100 text-orange-800",
  closed_won: "bg-lime-100 text-lime-800",
  closed_lost: "bg-gray-100 text-gray-600",
};

export const CRM_STAGE_DOT_COLORS: Record<string, string> = {
  outreach: "bg-blue-500",
  reply_received: "bg-emerald-500",
  review_needed: "bg-amber-500",
  negotiating: "bg-purple-500",
  meeting_scheduled: "bg-indigo-500",
  contract_pending: "bg-orange-500",
  closed_won: "bg-lime-500",
  closed_lost: "bg-gray-400",
};

// Legacy color maps (used by detail pages)
export const STAGE_COLORS: Record<string, string> = CRM_STAGE_COLORS;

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
