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
  outreach: "bg-blue-100 text-blue-800 dark:bg-blue-900 dark:text-blue-300",
  reply_received: "bg-green-100 text-green-800 dark:bg-green-900 dark:text-green-300",
  review_needed: "bg-yellow-100 text-yellow-800 dark:bg-yellow-900 dark:text-yellow-300",
  closed: "bg-gray-100 text-gray-800 dark:bg-gray-900 dark:text-gray-300",
};

export const STATUS_COLORS: Record<string, string> = {
  pending: "bg-yellow-100 text-yellow-800",
  approved: "bg-green-100 text-green-800",
  sent: "bg-blue-100 text-blue-800",
  stale: "bg-red-100 text-red-800",
  uncertain: "bg-orange-100 text-orange-800",
};

export const NEGOTIATION_COLORS: Record<string, string> = {
  open: "bg-blue-500",
  quote_received: "bg-yellow-500",
  counter_sent: "bg-orange-500",
  revised_received: "bg-purple-500",
  agreed: "bg-green-500",
  escalated: "bg-red-500",
  closed: "bg-gray-500",
};

export const CONTRACT_STATES = ["draft", "sent", "viewed", "signed", "verified"] as const;
