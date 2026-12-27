"use client";

import Link from "next/link";
import { useNegotiations } from "@/lib/hooks/use-negotiations";
import { NEGOTIATION_COLORS } from "@/lib/constants";
import type { Negotiation } from "@/lib/types";
import { Card, CardContent } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Skeleton } from "@/components/ui/skeleton";

const STATUSES = [
  "open",
  "quote_received",
  "counter_sent",
  "revised_received",
  "agreed",
  "escalated",
  "closed",
] as const;

function humanize(status: string): string {
  return status
    .replace(/_/g, " ")
    .replace(/\b\w/g, (c) => c.toUpperCase());
}

function formatCurrency(amount: number | null, currency: string): string {
  if (amount == null) return "\u2014";
  return new Intl.NumberFormat("en-US", {
    style: "currency",
    currency,
    minimumFractionDigits: 0,
    maximumFractionDigits: 0,
  }).format(amount);
}

function formatDate(value: string): string {
  return new Date(value).toLocaleDateString();
}

function NegotiationCard({ negotiation }: { negotiation: Negotiation }) {
  const latestRound =
    negotiation.rounds && negotiation.rounds.length > 0
      ? negotiation.rounds[negotiation.rounds.length - 1]
      : null;

  return (
    <Card size="sm">
      <CardContent className="space-y-1.5">
        <Link
          href={`/creators/${negotiation.creator}`}
          className="text-sm font-medium hover:underline truncate block"
        >
          {negotiation.creator}
        </Link>
        <div className="flex items-center justify-between text-xs text-muted-foreground">
          <span>Budget</span>
          <span className="font-medium text-foreground">
            {formatCurrency(negotiation.budget_limit, negotiation.budget_currency)}
          </span>
        </div>
        {latestRound && (
          <div className="flex items-center justify-between text-xs text-muted-foreground">
            <span>Latest</span>
            <span className="font-medium text-foreground">
              {formatCurrency(latestRound.amount, latestRound.currency)}
            </span>
          </div>
        )}
        <p className="text-[11px] text-muted-foreground">
          {formatDate(negotiation.created_at)}
        </p>
      </CardContent>
    </Card>
  );
}

function KanbanColumn({
  status,
  negotiations,
}: {
  status: string;
  negotiations: Negotiation[];
}) {
  const colorClass = NEGOTIATION_COLORS[status] ?? "bg-gray-500";

  return (
    <div className="flex min-w-[220px] flex-1 flex-col gap-2">
      <div className="flex items-center gap-2 pb-2">
        <span className={`inline-block h-3 w-3 rounded-full ${colorClass}`} />
        <h3 className="text-sm font-semibold">{humanize(status)}</h3>
        <Badge variant="secondary" className="ml-auto text-[10px]">
          {negotiations.length}
        </Badge>
      </div>
      <div className="flex flex-col gap-2">
        {negotiations.length === 0 ? (
          <p className="py-4 text-center text-xs text-muted-foreground">
            None
          </p>
        ) : (
          negotiations.map((n) => (
            <NegotiationCard key={n.id} negotiation={n} />
          ))
        )}
      </div>
    </div>
  );
}

function LoadingSkeleton() {
  return (
    <div className="flex gap-4 overflow-x-auto pb-4">
      {STATUSES.map((status) => (
        <div key={status} className="flex min-w-[220px] flex-1 flex-col gap-2">
          <div className="flex items-center gap-2 pb-2">
            <Skeleton className="h-3 w-3 rounded-full" />
            <Skeleton className="h-4 w-24" />
            <Skeleton className="ml-auto h-5 w-6 rounded-full" />
          </div>
          {Array.from({ length: 2 }).map((_, i) => (
            <Skeleton key={i} className="h-24 w-full rounded-xl" />
          ))}
        </div>
      ))}
    </div>
  );
}

export default function NegotiationsPage() {
  const { data, isLoading } = useNegotiations();

  const grouped = new Map<string, Negotiation[]>();
  for (const status of STATUSES) {
    grouped.set(status, []);
  }
  if (data) {
    for (const neg of data) {
      const list = grouped.get(neg.status);
      if (list) {
        list.push(neg);
      } else {
        // Unknown status -- put it in open as a fallback
        grouped.get("open")!.push(neg);
      }
    }
  }

  const isEmpty = data && data.length === 0;

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-semibold tracking-tight" style={{ color: "#10130c" }}>Negotiations</h1>
        <p className="mt-1 text-sm" style={{ color: "#5a6052" }}>Track deal progress across all active creators.</p>
      </div>

      {isLoading ? (
        <LoadingSkeleton />
      ) : isEmpty ? (
        <Card>
          <CardContent className="py-10 text-center">
            <p className="text-sm text-muted-foreground">
              No negotiations yet. Start outreach to begin negotiating with
              creators.
            </p>
          </CardContent>
        </Card>
      ) : (
        <div className="flex gap-4 overflow-x-auto pb-4">
          {STATUSES.map((status) => (
            <KanbanColumn
              key={status}
              status={status}
              negotiations={grouped.get(status) ?? []}
            />
          ))}
        </div>
      )}
    </div>
  );
}
