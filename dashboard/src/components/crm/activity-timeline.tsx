"use client";

import { Mail, HandshakeIcon, Calendar, FileText, Flag } from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { STATUS_COLORS } from "@/lib/constants";
import type { TimelineEntry, TimelineEntryKind } from "@/lib/hooks/use-creator-timeline";

const KIND_ICONS: Record<TimelineEntryKind, React.ElementType> = {
  email: Mail,
  negotiation: HandshakeIcon,
  meeting: Calendar,
  contract: FileText,
  milestone: Flag,
};

const KIND_COLORS: Record<TimelineEntryKind, string> = {
  email: "bg-blue-100 text-blue-700",
  negotiation: "bg-purple-100 text-purple-700",
  meeting: "bg-indigo-100 text-indigo-700",
  contract: "bg-orange-100 text-orange-700",
  milestone: "bg-lime-100 text-lime-700",
};

function formatDate(value: string): string {
  if (!value) return "";
  return new Date(value).toLocaleString();
}

export function ActivityTimeline({ entries }: { entries: TimelineEntry[] }) {
  if (entries.length === 0) {
    return (
      <p className="py-8 text-center text-sm text-muted-foreground">
        No activity yet.
      </p>
    );
  }

  return (
    <div className="space-y-0">
      {entries.map((entry) => {
        const Icon = KIND_ICONS[entry.kind];
        const iconColor = KIND_COLORS[entry.kind];
        return (
          <div
            key={entry.id}
            className="flex gap-3 border-l-2 border-muted pl-4 pb-4 last:border-transparent"
          >
            <div
              className={`mt-0.5 flex h-7 w-7 shrink-0 items-center justify-center rounded-full ${iconColor}`}
            >
              <Icon className="h-3.5 w-3.5" />
            </div>
            <div className="flex-1 min-w-0 space-y-0.5">
              <div className="flex items-center gap-2">
                <span className="text-sm font-medium">{entry.title}</span>
                <Badge
                  variant="outline"
                  className={`text-[10px] ${STATUS_COLORS[entry.status] ?? ""}`}
                >
                  {entry.status}
                </Badge>
              </div>
              {entry.description && (
                <p className="text-xs text-muted-foreground truncate">
                  {entry.description}
                </p>
              )}
              {entry.date && (
                <p className="text-[11px] text-muted-foreground">
                  {formatDate(entry.date)}
                </p>
              )}
            </div>
          </div>
        );
      })}
    </div>
  );
}
