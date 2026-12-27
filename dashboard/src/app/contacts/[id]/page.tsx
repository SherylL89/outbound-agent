"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { useCreator } from "@/lib/hooks/use-creators";
import { useNegotiationForCreator } from "@/lib/hooks/use-negotiations";
import { useMeetingsForCreator } from "@/lib/hooks/use-meetings";
import { useContractsForCreator } from "@/lib/hooks/use-contracts";
import { useCreatorTimeline } from "@/lib/hooks/use-creator-timeline";
import { CRM_STAGE_COLORS, CRM_STAGE_LABELS, STATUS_COLORS } from "@/lib/constants";
import type { Creator, Action, Milestone } from "@/lib/types";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Skeleton } from "@/components/ui/skeleton";
import { ActivityTimeline } from "@/components/crm/activity-timeline";
import { StageStepper } from "@/components/crm/stage-stepper";
import { apiFetch } from "@/lib/api";
import { useState } from "react";

type EnrichedCreator = Creator & {
  actions?: Action[];
  events?: any[];
  milestones?: Milestone[];
};

function formatDate(value: string | null | undefined): string {
  if (!value) return "\u2014";
  return new Date(value).toLocaleDateString();
}

export default function ContactDetailPage() {
  const params = useParams();
  const id = params.id as string;
  const [approving, setApproving] = useState<string | null>(null);

  const { data: creator, isLoading: creatorLoading, mutate: mutateCreator } = useCreator(id) as {
    data: EnrichedCreator | undefined;
    isLoading: boolean;
    mutate: () => void;
  };
  const { data: negotiation, isLoading: negLoading } = useNegotiationForCreator(id);
  const { data: meetings, isLoading: meetLoading } = useMeetingsForCreator(id);
  const { data: contracts, isLoading: contLoading } = useContractsForCreator(id);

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

  async function handleApprove(actionId: string) {
    setApproving(actionId);
    try {
      await apiFetch(`/api/pilot/actions/${actionId}/approve`, {
        method: "POST",
        body: JSON.stringify({ actor: "dashboard" }),
      });
      mutateCreator();
    } catch (err) {
      console.error("Failed to approve:", err);
    } finally {
      setApproving(null);
    }
  }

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

  if (!creator) {
    return (
      <div className="space-y-4">
        <Link href="/contacts" className="text-sm text-muted-foreground hover:underline">
          &larr; Contacts
        </Link>
        <p className="text-sm text-muted-foreground">Contact not found.</p>
      </div>
    );
  }

  const pendingActions = actions.filter((a) => a.status === "pending");

  return (
    <div className="space-y-6">
      {/* Breadcrumb */}
      <div className="flex items-center gap-2 text-sm">
        <Link href="/contacts" className="text-muted-foreground hover:underline">
          Contacts
        </Link>
        <span className="text-muted-foreground">/</span>
        <span className="font-medium">{creator.name}</span>
      </div>

      {/* Two-column layout */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-5">
        {/* Left: Activity Timeline */}
        <div className="lg:col-span-3 space-y-4">
          {/* Pending approvals */}
          {pendingActions.length > 0 && (
            <Card className="rounded-2xl border-amber-200 bg-amber-50/50">
              <CardHeader className="pb-2">
                <CardTitle className="text-sm text-amber-800">
                  {pendingActions.length} Pending Approval{pendingActions.length > 1 ? "s" : ""}
                </CardTitle>
              </CardHeader>
              <CardContent className="space-y-2">
                {pendingActions.map((a) => (
                  <div
                    key={a.id}
                    className="flex items-center justify-between rounded-lg border border-amber-200 bg-white p-3"
                  >
                    <div className="text-sm">
                      <span className="font-medium">{a.kind.replace(/_/g, " ")}</span>
                      <span className="text-muted-foreground ml-2 text-xs">
                        {formatDate(a.created_at)}
                      </span>
                    </div>
                    <button
                      onClick={() => handleApprove(a.id)}
                      disabled={approving === a.id}
                      className="rounded-full px-3 py-1 text-xs font-medium transition-colors disabled:opacity-50"
                      style={{ background: "var(--lime)", color: "var(--on-lime)" }}
                    >
                      {approving === a.id ? "Approving\u2026" : "Approve"}
                    </button>
                  </div>
                ))}
              </CardContent>
            </Card>
          )}

          {/* Timeline */}
          <Card className="rounded-2xl">
            <CardHeader>
              <CardTitle className="text-base">Activity Timeline</CardTitle>
            </CardHeader>
            <CardContent>
              {isLoading ? (
                <div className="space-y-3">
                  {Array.from({ length: 4 }).map((_, i) => (
                    <Skeleton key={i} className="h-14 w-full" />
                  ))}
                </div>
              ) : (
                <ActivityTimeline entries={timeline} />
              )}
            </CardContent>
          </Card>
        </div>

        {/* Right: Profile + Stage + Actions */}
        <div className="lg:col-span-2 space-y-4">
          {/* Profile card */}
          <Card className="rounded-2xl">
            <CardHeader>
              <CardTitle className="text-base">Profile</CardTitle>
            </CardHeader>
            <CardContent className="space-y-3 text-sm">
              <div className="flex justify-between">
                <span className="text-muted-foreground">Name</span>
                <span className="font-medium">{creator.name}</span>
              </div>
              <div className="flex justify-between">
                <span className="text-muted-foreground">Email</span>
                <span className="font-medium">{creator.email}</span>
              </div>
              <div className="flex justify-between">
                <span className="text-muted-foreground">Batch</span>
                <span className="font-medium">{creator.batch}</span>
              </div>
              <div className="flex justify-between">
                <span className="text-muted-foreground">Owner</span>
                <span className="font-medium">{creator.owner ?? "\u2014"}</span>
              </div>
              <div className="flex justify-between">
                <span className="text-muted-foreground">Stage</span>
                <Badge className={CRM_STAGE_COLORS[creator.stage] ?? ""}>
                  {CRM_STAGE_LABELS[creator.stage] ?? creator.stage.replace(/_/g, " ")}
                </Badge>
              </div>
              <div className="flex justify-between">
                <span className="text-muted-foreground">Status</span>
                <Badge variant={creator.paused ? "destructive" : "secondary"}>
                  {creator.paused ? "Paused" : "Active"}
                </Badge>
              </div>
            </CardContent>
          </Card>

          {/* Stage stepper */}
          <Card className="rounded-2xl">
            <CardHeader>
              <CardTitle className="text-base">Pipeline Stage</CardTitle>
            </CardHeader>
            <CardContent>
              <StageStepper currentStage={creator.stage} />
            </CardContent>
          </Card>

          {/* Stats card */}
          <Card className="rounded-2xl">
            <CardHeader>
              <CardTitle className="text-base">Stats</CardTitle>
            </CardHeader>
            <CardContent className="space-y-3 text-sm">
              <div className="flex justify-between">
                <span className="text-muted-foreground">Emails Sent</span>
                <span className="font-medium">{creator.sent_count}</span>
              </div>
              <div className="flex justify-between">
                <span className="text-muted-foreground">Last Sent</span>
                <span className="font-medium">{formatDate(creator.last_sent)}</span>
              </div>
              <div className="flex justify-between">
                <span className="text-muted-foreground">Last Inbound</span>
                <span className="font-medium">{formatDate(creator.last_inbound)}</span>
              </div>
              <div className="flex justify-between">
                <span className="text-muted-foreground">Next Due</span>
                <span className="font-medium">{formatDate(creator.next_due)}</span>
              </div>
              <div className="flex justify-between">
                <span className="text-muted-foreground">Next Action</span>
                <span className="font-medium">{creator.next_action}</span>
              </div>
            </CardContent>
          </Card>
        </div>
      </div>
    </div>
  );
}
