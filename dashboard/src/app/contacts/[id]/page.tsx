"use client";

import { useSWRConfig } from "swr";
import { LoadError } from "@/components/crm/load-error";
import Link from "next/link";
import { useParams } from "next/navigation";
import { useCreator } from "@/lib/hooks/use-creators";
import { useNegotiationForCreator } from "@/lib/hooks/use-negotiations";
import { useMeetingsForCreator } from "@/lib/hooks/use-meetings";
import { useContractsForCreator } from "@/lib/hooks/use-contracts";
import { useCreatorTimeline } from "@/lib/hooks/use-creator-timeline";
import { computeStage } from "@/lib/hooks/use-pipeline";
import { WORKFLOW_STAGE_COLORS, WORKFLOW_STAGE_LABELS } from "@/lib/constants";
import type { Creator, Action, Milestone } from "@/lib/types";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Skeleton } from "@/components/ui/skeleton";
import { ActivityTimeline } from "@/components/crm/activity-timeline";
import { StageStepper } from "@/components/crm/stage-stepper";
import { QuickActions } from "@/components/crm/quick-actions";
import { useCallback } from "react";

type EnrichedCreator = Creator & {
  actions?: Action[];
  milestones?: Milestone[];
};

function formatDate(value: string | null | undefined): string {
  if (!value) return "\u2014";
  return new Date(value).toLocaleDateString();
}

export default function ContactDetailPage() {
  const { mutate: globalMutate } = useSWRConfig();
  const params = useParams();
  const id = params.id as string;

  const { data: creator, isLoading: creatorLoading, error, mutate: mutateCreator } = useCreator(id) as {
    data: EnrichedCreator | undefined;
    isLoading: boolean;
    error?: Error;
    mutate: () => void;
  };
  const { data: negotiation, isLoading: negLoading, mutate: mutateNeg } = useNegotiationForCreator(id);
  const { data: meetings, isLoading: meetLoading, mutate: mutateMeet } = useMeetingsForCreator(id);
  const { data: contracts, isLoading: contLoading, mutate: mutateCont } = useContractsForCreator(id);

  const actions = creator?.actions ?? [];
  const milestones = creator?.milestones ?? [];

  const timeline = useCreatorTimeline({
    actions,
    negotiation: negotiation ?? null,
    meetings: meetings ?? [],
    contracts: contracts ?? [],
    milestones,
  });

  const isLoading = creatorLoading || negLoading || meetLoading || contLoading;

  const hasActiveNegotiation = !!negotiation && negotiation.status !== "closed";

  const refreshAll = useCallback(() => {
    mutateCreator();
    mutateNeg();
    mutateMeet();
    mutateCont();
    void globalMutate(
      (key) => typeof key === "string" &&
        (key === "/api/pilot/creators" || key.startsWith("/api/pilot/creators?") ||
          key === "/api/pilot/summary"),
      undefined,
      { revalidate: true },
    );
  }, [globalMutate, mutateCreator, mutateNeg, mutateMeet, mutateCont]);

  if (creatorLoading) {
    return (
      <div className="space-y-6">
        <Skeleton className="h-6 w-[200px]" />
        <div className="grid grid-cols-5 gap-6">
          <div className="col-span-3 space-y-3">
            <Skeleton className="h-20 w-full" />
            <Skeleton className="h-20 w-full" />
          </div>
          <div className="col-span-2 space-y-3">
            <Skeleton className="h-40 w-full" />
          </div>
        </div>
      </div>
    );
  }

  if (error || !creator) {
    return (
      <div className="space-y-4">
        <Link href="/contacts" className="text-sm text-muted-foreground hover:underline">
          &larr; Contacts
        </Link>
        {error ? (
          <LoadError resource="contact" retry={mutateCreator} />
        ) : (
          <p className="text-sm text-muted-foreground">Contact not found.</p>
        )}
      </div>
    );
  }

  const workflowStage = creator.workflow_stage ??
    computeStage(creator, negotiation ?? null, meetings ?? [], contracts ?? []);

  return (
    <div className="space-y-6">
      {/* Breadcrumb */}
      <div className="flex items-center gap-2 text-sm">
        <Link href="/contacts" className="text-muted-foreground hover:underline">
          &larr; Contacts
        </Link>
      </div>
      <h1 className="page-title break-words">{creator.name}</h1>

      {/* Two-column layout */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-5">
        {/* Left: Activity Timeline */}
        <div className="lg:col-span-3 space-y-4">
          {/* Timeline */}
          <Card className="rounded-2xl">
            <CardHeader>
              <CardTitle className="text-lg">Activity Timeline</CardTitle>
            </CardHeader>
            <CardContent>
              {isLoading ? (
                <div className="space-y-3">
                  {Array.from({ length: 4 }).map((_, i) => (
                    <Skeleton key={i} className="h-14 w-full" />
                  ))}
                </div>
              ) : (
                <ActivityTimeline
                  entries={timeline}
                  negotiationId={negotiation?.id}
                  onRefresh={refreshAll}
                />
              )}
            </CardContent>
          </Card>
        </div>

        {/* Right: Profile + Stage + Quick Actions */}
        <div className="lg:col-span-2 space-y-4">
          {/* Profile card */}
          <Card className="rounded-2xl">
            <CardHeader>
              <CardTitle className="text-lg">Profile</CardTitle>
            </CardHeader>
            <CardContent className="space-y-4 text-sm">
              <div className="flex justify-between gap-4 text-right [overflow-wrap:anywhere] [&>span:first-child]:shrink-0">
                <span className="text-muted-foreground">Name</span>
                <span className="font-medium">{creator.name}</span>
              </div>
              <div className="flex justify-between gap-4 text-right [overflow-wrap:anywhere] [&>span:first-child]:shrink-0">
                <span className="text-muted-foreground">Email</span>
                <span className="font-medium">{creator.email}</span>
              </div>
              <div className="flex justify-between gap-4 text-right [overflow-wrap:anywhere] [&>span:first-child]:shrink-0">
                <span className="text-muted-foreground">Batch</span>
                <span className="font-medium">{creator.batch}</span>
              </div>
              <div className="flex justify-between gap-4 text-right [overflow-wrap:anywhere] [&>span:first-child]:shrink-0">
                <span className="text-muted-foreground">Owner</span>
                <span className="font-medium">{creator.owner ?? "\u2014"}</span>
              </div>
              <div className="flex justify-between gap-4 text-right [overflow-wrap:anywhere] [&>span:first-child]:shrink-0">
                <span className="text-muted-foreground">Stage</span>
                <Badge className={WORKFLOW_STAGE_COLORS[workflowStage] ?? ""}>
                  {WORKFLOW_STAGE_LABELS[workflowStage] ??
                    workflowStage.replace(/_/g, " ")}
                </Badge>
              </div>
              <div className="flex justify-between gap-4 text-right [overflow-wrap:anywhere] [&>span:first-child]:shrink-0">
                <span className="text-muted-foreground">Emails Sent</span>
                <span className="font-medium">{creator.sent_count}</span>
              </div>
              <div className="flex justify-between gap-4 text-right [overflow-wrap:anywhere] [&>span:first-child]:shrink-0">
                <span className="text-muted-foreground">Next Action</span>
                <span className="font-medium">{creator.next_action}</span>
              </div>
            </CardContent>
          </Card>

          {/* Stage stepper */}
          <Card className="rounded-2xl">
            <CardHeader>
              <CardTitle className="text-lg">Workflow Stage</CardTitle>
            </CardHeader>
            <CardContent>
              <StageStepper currentStage={workflowStage} />
            </CardContent>
          </Card>

          {/* Quick Actions */}
          <Card className="rounded-2xl">
            <CardContent>
              <QuickActions
                creatorId={id}
                currentStage={workflowStage}
                hasActiveNegotiation={hasActiveNegotiation}
                onRefresh={refreshAll}
              />
            </CardContent>
          </Card>
        </div>
      </div>
    </div>
  );
}
