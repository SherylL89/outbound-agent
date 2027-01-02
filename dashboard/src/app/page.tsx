"use client";

import { useState } from "react";
import { useSummary } from "@/lib/hooks/use-summary";
import { usePipeline } from "@/lib/hooks/use-pipeline";
import { PipelineBoard } from "@/components/crm/pipeline-board";
import { OwnerFilter } from "@/components/crm/owner-filter";
import { LoadError } from "@/components/crm/load-error";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Users, Inbox, TrendingUp, Briefcase, AlertCircle, Trophy } from "lucide-react";
import Link from "next/link";
import type { TeamLeaderRow } from "@/lib/hooks/use-pipeline";

function StatCard({
  title,
  value,
  icon: Icon,
  href,
  highlight,
}: {
  title: string;
  value: number | string;
  icon: React.ElementType;
  href?: string;
  highlight?: boolean;
}) {
  const content = (
    <Card
      className={`h-full rounded-2xl transition-shadow in-[a]:hover:shadow-md ${
        highlight ? "border-amber-300 bg-amber-50/50 dark:bg-amber-950/20" : ""
      }`}
    >
      <CardContent className="flex flex-row-reverse items-start justify-between gap-2">
        <div className="hidden rounded-full bg-muted p-2 sm:block">
          <Icon
            className={`h-5 w-5 ${highlight ? "text-amber-600" : "text-forest"}`}
          />
        </div>
        <div>
          <p className="text-sm text-muted-foreground">{title}</p>
          <p className="mt-2 text-3xl font-semibold tracking-[-.045em] tabular-nums">
            {value}
          </p>
        </div>
      </CardContent>
    </Card>
  );
  return href ? <Link href={href}>{content}</Link> : content;
}

export default function PipelinePage() {
  const [ownerFilter, setOwnerFilter] = useState("all");
  const { cards, metrics, owners, isLoading, teamLeaderboard, error, mutate } = usePipeline();
  const { data: summary, error: summaryError, mutate: reloadSummary } = useSummary();
  if (error || isLoading) {
    return (
      <div className="space-y-8">
        <h1 className="page-title">Pipeline</h1>
        {error ? <LoadError resource="pipeline" retry={mutate} /> :
          <PipelineBoard cards={[]} isLoading />}
      </div>
    );
  }

  const pendingCount = summary?.pending_decisions.length ?? "—";
  const filteredCards =
    ownerFilter === "all"
      ? cards
      : cards.filter((c) => c.owner === ownerFilter);

  return (
    <div className="space-y-8">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="page-title">Pipeline</h1>
          <p className="mt-2 text-sm text-muted-foreground">
            Track contacts through your outreach workflow.
          </p>
        </div>
        <OwnerFilter owners={owners} value={ownerFilter} onChange={setOwnerFilter} />
      </div>

      {summaryError && <LoadError resource="pending approvals" retry={reloadSummary} />}

      {/* Funnel metrics */}
      <div className="grid grid-cols-2 gap-4 lg:grid-cols-5">
        <StatCard
          title="Total Contacts"
          value={filteredCards.length}
          icon={Users}
          href="/contacts"
        />
        <StatCard
          title="Response Rate"
          value={`${metrics.responseRate}%`}
          icon={TrendingUp}
        />
        <StatCard
          title="Active Deals"
          value={filteredCards.filter((c) =>
            ["negotiating", "meeting", "contracting"].includes(c.stage),
          ).length}
          icon={Briefcase}
        />
        <StatCard
          title="Overdue Follow-ups"
          value={metrics.overdueCount}
          icon={AlertCircle}
          highlight={metrics.overdueCount > 0}
          href="/contacts"
        />
        <StatCard
          title="Pending Approvals"
          value={pendingCount}
          icon={Inbox}
          href="/inbox"
        />
      </div>

      {/* Team Leaderboard */}
      {teamLeaderboard.length > 0 && (
        <Card className="rounded-2xl">
          <CardHeader className="pb-2">
            <CardTitle className="flex items-center gap-2 text-sm font-semibold">
              <Trophy className="h-4 w-4 text-amber-500" />
              Team Leaderboard
            </CardTitle>
          </CardHeader>
          <CardContent>
            <div className="flex flex-wrap gap-3">
              {teamLeaderboard.map((row: TeamLeaderRow, i: number) => (
                <div
                  key={row.owner}
                  className="flex items-center gap-3 rounded-xl border px-4 py-2.5 min-w-[160px]"
                >
                  <span className="text-lg font-bold text-muted-foreground">
                    #{i + 1}
                  </span>
                  <div>
                    <p className="text-sm font-semibold">{row.owner}</p>
                    <p className="text-xs text-muted-foreground">
                      {row.total} contacts · {row.activeDeals} active ·{" "}
                      {row.closedWon} won
                    </p>
                  </div>
                </div>
              ))}
            </div>
          </CardContent>
        </Card>
      )}

      {/* Kanban board */}
      {cards.length === 0 ? (
        <Card className="rounded-2xl">
          <CardContent className="py-10 text-center">
            <p className="text-sm text-muted-foreground">
              No contacts yet. Use the{" "}
              <Link
                href="/simulator"
                className="font-medium text-forest underline underline-offset-2"
              >
                Simulator
              </Link>{" "}
              to generate data, or{" "}
              <Link
                href="/contacts"
                className="font-medium text-forest underline underline-offset-2"
              >
                add contacts
              </Link>{" "}
              manually.
            </p>
          </CardContent>
        </Card>
      ) : (
        <PipelineBoard cards={filteredCards} isLoading={isLoading} />
      )}
    </div>
  );
}
