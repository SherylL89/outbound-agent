"use client";

import { useState } from "react";
import useSWR from "swr";
import { fetcher } from "@/lib/api";
import type { Summary } from "@/lib/types";
import { usePipeline } from "@/lib/hooks/use-pipeline";
import { PipelineBoard } from "@/components/crm/pipeline-board";
import { OwnerFilter } from "@/components/crm/owner-filter";
import { Card, CardContent } from "@/components/ui/card";
import { Users, Inbox, TrendingUp, Briefcase } from "lucide-react";
import Link from "next/link";

function StatCard({
  title,
  value,
  icon: Icon,
  href,
}: {
  title: string;
  value: number | string;
  icon: React.ElementType;
  href?: string;
}) {
  const content = (
    <Card className="h-full rounded-2xl transition-shadow in-[a]:hover:shadow-md">
      <CardContent className="flex flex-row-reverse items-start justify-between gap-2">
        <div
          className="hidden rounded-full bg-muted p-2 sm:block"
        >
          <Icon className="h-5 w-5 text-forest" />
        </div>
        <div>
          <p className="text-sm text-muted-foreground">{title}</p>
          <p className="mt-2 text-3xl font-semibold tracking-[-.045em] tabular-nums">{value}</p>
        </div>
      </CardContent>
    </Card>
  );
  return href ? <Link href={href}>{content}</Link> : content;
}

export default function PipelinePage() {
  const [ownerFilter, setOwnerFilter] = useState("all");
  const { cards, metrics, owners, isLoading } = usePipeline();
  const { data: summary } = useSWR<Summary>("/api/pilot/summary", fetcher, {
    refreshInterval: 10000,
  });

  const pendingCount = summary?.pending_decisions.length ?? 0;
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

      {/* Funnel metrics */}
      <div className="grid grid-cols-2 gap-4 lg:grid-cols-4">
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
          title="Pending Approvals"
          value={pendingCount}
          icon={Inbox}
          href="/inbox"
        />
      </div>

      {/* Kanban board */}
      {cards.length === 0 && !isLoading ? (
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
