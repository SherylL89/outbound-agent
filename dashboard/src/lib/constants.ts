import {
  LayoutDashboard,
  Users,
  Inbox,
  HandshakeIcon,
  Calendar,
  FileText,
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

export const OPERATIONS_NAV: NavItem[] = [
  { label: "Overview", href: "/", icon: LayoutDashboard },
  { label: "Creators", href: "/creators", icon: Users },
  { label: "Inbox", href: "/actions", icon: Inbox },
  { label: "Negotiations", href: "/negotiations", icon: HandshakeIcon },
  { label: "Meetings", href: "/meetings", icon: Calendar },
  { label: "Contracts", href: "/contracts", icon: FileText },
  { label: "Templates", href: "/templates", icon: Mail },
];

export const MONITORING_NAV: NavItem[] = [
  { label: "Simulator", href: "/simulator", icon: FlaskConical },
  { label: "Evaluations", href: "/evals", icon: BarChart3 },
  { label: "Deploy", href: "/deploy", icon: Settings },
];

export const STAGE_COLORS: Record<string, string> = {
  outreach: "bg-yellow-100 text-yellow-900 dark:bg-yellow-900/30 dark:text-yellow-400",
  reply_received: "bg-emerald-100 text-emerald-800 dark:bg-emerald-900/30 dark:text-emerald-400",
  review_needed: "bg-amber-100 text-amber-800 dark:bg-amber-900/30 dark:text-amber-400",
  closed: "bg-muted text-muted-foreground",
};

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
