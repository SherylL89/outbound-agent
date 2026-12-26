"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { useCreator } from "@/lib/hooks/use-creators";
import { useNegotiationForCreator } from "@/lib/hooks/use-negotiations";
import { useMeetingsForCreator } from "@/lib/hooks/use-meetings";
import { useContractsForCreator } from "@/lib/hooks/use-contracts";
import type { Creator, Action, Milestone, Negotiation, Meeting, Contract } from "@/lib/types";
import { STAGE_COLORS, STATUS_COLORS, NEGOTIATION_COLORS } from "@/lib/constants";
import { Badge } from "@/components/ui/badge";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { Skeleton } from "@/components/ui/skeleton";

type EnrichedCreator = Creator & {
  actions?: Action[];
  events?: any[];
  milestones?: Milestone[];
};

function formatDate(value: string | null | undefined): string {
  if (!value) return "\u2014";
  return new Date(value).toLocaleDateString();
}

function formatDateTime(value: string | null | undefined): string {
  if (!value) return "\u2014";
  return new Date(value).toLocaleString();
}

function LoadingSkeleton() {
  return (
    <div className="space-y-6">
      <Skeleton className="h-6 w-[300px]" />
      <Skeleton className="h-10 w-full max-w-md" />
      <div className="grid grid-cols-2 gap-4">
        {Array.from({ length: 6 }).map((_, i) => (
          <Skeleton key={i} className="h-20 w-full" />
        ))}
      </div>
    </div>
  );
}

export default function CreatorDetailPage() {
  const params = useParams();
  const id = params.id as string;

  const { data: creator, isLoading: creatorLoading } = useCreator(id) as {
    data: EnrichedCreator | undefined;
    isLoading: boolean;
  };
  const { data: negotiation, isLoading: negLoading } = useNegotiationForCreator(id);
  const { data: meetings, isLoading: meetingsLoading } = useMeetingsForCreator(id);
  const { data: contracts, isLoading: contractsLoading } = useContractsForCreator(id);

  if (creatorLoading) {
    return (
      <div className="space-y-6">
        <Skeleton className="h-6 w-[200px]" />
        <LoadingSkeleton />
      </div>
    );
  }

  if (!creator) {
    return (
      <div className="space-y-4">
        <Link href="/creators" className="text-sm text-muted-foreground hover:underline">
          &larr; Creators
        </Link>
        <p className="text-sm text-muted-foreground">Creator not found.</p>
      </div>
    );
  }

  const actions = creator.actions ?? [];
  const milestones = creator.milestones ?? [];

  return (
    <div className="space-y-6">
      {/* Breadcrumb */}
      <div className="flex items-center gap-2 text-sm">
        <Link href="/creators" className="text-muted-foreground hover:underline">
          Creators
        </Link>
        <span className="text-muted-foreground">/</span>
        <span className="font-medium">{creator.name}</span>
      </div>

      {/* Tabs */}
      <Tabs defaultValue="overview" className="space-y-4">
        <TabsList>
          <TabsTrigger value="overview">Overview</TabsTrigger>
          <TabsTrigger value="actions">Emails/Actions</TabsTrigger>
          <TabsTrigger value="negotiation">Negotiation</TabsTrigger>
          <TabsTrigger value="meetings">Meetings</TabsTrigger>
          <TabsTrigger value="contracts">Contracts</TabsTrigger>
        </TabsList>

        {/* Overview Tab */}
        <TabsContent value="overview" className="space-y-4">
          <div className="grid gap-4 md:grid-cols-2">
            {/* Creator Info Card */}
            <Card>
              <CardHeader>
                <CardTitle>Creator Info</CardTitle>
              </CardHeader>
              <CardContent className="space-y-3">
                <div className="flex justify-between">
                  <span className="text-sm text-muted-foreground">Name</span>
                  <span className="text-sm font-medium">{creator.name}</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-sm text-muted-foreground">Email</span>
                  <span className="text-sm font-medium">{creator.email}</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-sm text-muted-foreground">Batch</span>
                  <span className="text-sm font-medium">{creator.batch}</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-sm text-muted-foreground">Stage</span>
                  <Badge
                    variant="secondary"
                    className={STAGE_COLORS[creator.stage] ?? ""}
                  >
                    {creator.stage.replace(/_/g, " ")}
                  </Badge>
                </div>
                <div className="flex justify-between">
                  <span className="text-sm text-muted-foreground">Owner</span>
                  <span className="text-sm font-medium">{creator.owner ?? "\u2014"}</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-sm text-muted-foreground">Roster</span>
                  <span className="text-sm font-medium">
                    {creator.roster ? "Yes" : "No"}
                  </span>
                </div>
                <div className="flex justify-between">
                  <span className="text-sm text-muted-foreground">Paused</span>
                  <Badge variant={creator.paused ? "destructive" : "secondary"}>
                    {creator.paused ? "Paused" : "Active"}
                  </Badge>
                </div>
              </CardContent>
            </Card>

            {/* Stats Card */}
            <Card>
              <CardHeader>
                <CardTitle>Activity Stats</CardTitle>
              </CardHeader>
              <CardContent className="space-y-3">
                <div className="flex justify-between">
                  <span className="text-sm text-muted-foreground">Sent Count</span>
                  <span className="text-sm font-medium">{creator.sent_count}</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-sm text-muted-foreground">Last Sent</span>
                  <span className="text-sm font-medium">{formatDate(creator.last_sent)}</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-sm text-muted-foreground">Last Inbound</span>
                  <span className="text-sm font-medium">{formatDate(creator.last_inbound)}</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-sm text-muted-foreground">Next Due</span>
                  <span className="text-sm font-medium">{formatDate(creator.next_due)}</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-sm text-muted-foreground">Next Action</span>
                  <span className="text-sm font-medium">{creator.next_action}</span>
                </div>
              </CardContent>
            </Card>
          </div>

          {/* Milestones */}
          {milestones.length > 0 && (
            <Card>
              <CardHeader>
                <CardTitle>Milestones</CardTitle>
              </CardHeader>
              <CardContent>
                <Table>
                  <TableHeader>
                    <TableRow>
                      <TableHead>Scope</TableHead>
                      <TableHead>Name</TableHead>
                      <TableHead>Status</TableHead>
                      <TableHead>Evidence</TableHead>
                    </TableRow>
                  </TableHeader>
                  <TableBody>
                    {milestones.map((m, i) => (
                      <TableRow key={i}>
                        <TableCell>{m.scope}</TableCell>
                        <TableCell className="font-medium">{m.name}</TableCell>
                        <TableCell>
                          <Badge
                            variant="secondary"
                            className={STATUS_COLORS[m.status] ?? ""}
                          >
                            {m.status}
                          </Badge>
                        </TableCell>
                        <TableCell className="text-muted-foreground max-w-[200px] truncate">
                          {m.evidence || "\u2014"}
                        </TableCell>
                      </TableRow>
                    ))}
                  </TableBody>
                </Table>
              </CardContent>
            </Card>
          )}
        </TabsContent>

        {/* Emails/Actions Tab */}
        <TabsContent value="actions">
          {creatorLoading ? (
            <LoadingSkeleton />
          ) : actions.length === 0 ? (
            <p className="text-sm text-muted-foreground">No actions recorded.</p>
          ) : (
            <Table>
              <TableHeader>
                <TableRow>
                  <TableHead>Kind</TableHead>
                  <TableHead>Status</TableHead>
                  <TableHead>Payload</TableHead>
                  <TableHead>Created</TableHead>
                  <TableHead>Approved By</TableHead>
                </TableRow>
              </TableHeader>
              <TableBody>
                {actions.map((action: Action) => (
                  <TableRow key={action.id}>
                    <TableCell className="font-medium">{action.kind}</TableCell>
                    <TableCell>
                      <Badge
                        variant="secondary"
                        className={STATUS_COLORS[action.status] ?? ""}
                      >
                        {action.status}
                      </Badge>
                    </TableCell>
                    <TableCell
                      className="text-muted-foreground max-w-[300px] truncate"
                      title={action.payload}
                    >
                      {action.payload.length > 100
                        ? action.payload.slice(0, 100) + "\u2026"
                        : action.payload}
                    </TableCell>
                    <TableCell className="text-muted-foreground">
                      {formatDateTime(action.created_at)}
                    </TableCell>
                    <TableCell className="text-muted-foreground">
                      {action.approved_by ?? "\u2014"}
                    </TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>
          )}
        </TabsContent>

        {/* Negotiation Tab */}
        <TabsContent value="negotiation">
          {negLoading ? (
            <LoadingSkeleton />
          ) : !negotiation ? (
            <p className="text-sm text-muted-foreground">No negotiation started.</p>
          ) : (
            <div className="space-y-4">
              <Card>
                <CardHeader>
                  <CardTitle>Negotiation Details</CardTitle>
                </CardHeader>
                <CardContent className="space-y-3">
                  <div className="flex justify-between">
                    <span className="text-sm text-muted-foreground">Status</span>
                    <Badge
                      variant="secondary"
                      className={NEGOTIATION_COLORS[negotiation.status] ? `text-white ${NEGOTIATION_COLORS[negotiation.status]}` : ""}
                    >
                      {negotiation.status.replace(/_/g, " ")}
                    </Badge>
                  </div>
                  <div className="flex justify-between">
                    <span className="text-sm text-muted-foreground">Budget Limit</span>
                    <span className="text-sm font-medium">
                      {negotiation.budget_limit != null
                        ? `${negotiation.budget_limit} ${negotiation.budget_currency}`
                        : "\u2014"}
                    </span>
                  </div>
                  <div className="flex justify-between">
                    <span className="text-sm text-muted-foreground">Auto-Approve %</span>
                    <span className="text-sm font-medium">{negotiation.auto_approve_pct}%</span>
                  </div>
                  <div className="flex justify-between">
                    <span className="text-sm text-muted-foreground">Escalation %</span>
                    <span className="text-sm font-medium">{negotiation.escalation_pct}%</span>
                  </div>
                  <div className="flex justify-between">
                    <span className="text-sm text-muted-foreground">Created</span>
                    <span className="text-sm font-medium">{formatDateTime(negotiation.created_at)}</span>
                  </div>
                </CardContent>
              </Card>

              {/* Rounds Timeline */}
              {negotiation.rounds && negotiation.rounds.length > 0 && (
                <Card>
                  <CardHeader>
                    <CardTitle>Rounds</CardTitle>
                  </CardHeader>
                  <CardContent>
                    <div className="space-y-4">
                      {negotiation.rounds.map((round) => (
                        <div
                          key={round.id}
                          className="flex items-start gap-4 border-l-2 border-muted pl-4 pb-4"
                        >
                          <div className="flex-1 space-y-1">
                            <div className="flex items-center gap-2">
                              <span className="text-sm font-medium">
                                Round {round.seq}
                              </span>
                              <Badge variant="outline">{round.state}</Badge>
                              <span className="text-xs text-muted-foreground">
                                {round.actor}
                              </span>
                            </div>
                            <p className="text-sm">
                              {round.amount} {round.currency}
                            </p>
                            {round.notes && (
                              <p className="text-xs text-muted-foreground">{round.notes}</p>
                            )}
                            <p className="text-xs text-muted-foreground">
                              {formatDateTime(round.created_at)}
                            </p>
                          </div>
                        </div>
                      ))}
                    </div>
                  </CardContent>
                </Card>
              )}
            </div>
          )}
        </TabsContent>

        {/* Meetings Tab */}
        <TabsContent value="meetings">
          {meetingsLoading ? (
            <LoadingSkeleton />
          ) : !meetings || meetings.length === 0 ? (
            <p className="text-sm text-muted-foreground">No meetings.</p>
          ) : (
            <Table>
              <TableHeader>
                <TableRow>
                  <TableHead>Status</TableHead>
                  <TableHead>Proposed</TableHead>
                  <TableHead>Confirmed Slot</TableHead>
                  <TableHead>Completed</TableHead>
                  <TableHead>Outcome</TableHead>
                  <TableHead className="text-right">Reschedules</TableHead>
                </TableRow>
              </TableHeader>
              <TableBody>
                {meetings.map((meeting: Meeting) => (
                  <TableRow key={meeting.id}>
                    <TableCell>
                      <Badge
                        variant="secondary"
                        className={STATUS_COLORS[meeting.status] ?? ""}
                      >
                        {meeting.status}
                      </Badge>
                    </TableCell>
                    <TableCell className="text-muted-foreground">
                      {formatDateTime(meeting.proposed_at)}
                    </TableCell>
                    <TableCell className="text-muted-foreground">
                      {formatDateTime(meeting.confirmed_slot)}
                    </TableCell>
                    <TableCell className="text-muted-foreground">
                      {formatDateTime(meeting.completed_at)}
                    </TableCell>
                    <TableCell className="text-muted-foreground">
                      {meeting.outcome ?? "\u2014"}
                    </TableCell>
                    <TableCell className="text-right">
                      {meeting.reschedule_count}
                    </TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>
          )}
        </TabsContent>

        {/* Contracts Tab */}
        <TabsContent value="contracts">
          {contractsLoading ? (
            <LoadingSkeleton />
          ) : !contracts || contracts.length === 0 ? (
            <p className="text-sm text-muted-foreground">No contracts.</p>
          ) : (
            <Table>
              <TableHeader>
                <TableRow>
                  <TableHead>Kind</TableHead>
                  <TableHead>Status</TableHead>
                  <TableHead className="text-right">Amount</TableHead>
                  <TableHead>Sent</TableHead>
                  <TableHead>Signed</TableHead>
                  <TableHead>Verified</TableHead>
                  <TableHead className="text-right">Nudges</TableHead>
                </TableRow>
              </TableHeader>
              <TableBody>
                {contracts.map((contract: Contract) => (
                  <TableRow key={contract.id}>
                    <TableCell>
                      <Badge variant="outline">
                        {contract.kind.toUpperCase()}
                      </Badge>
                    </TableCell>
                    <TableCell>
                      <Badge
                        variant="secondary"
                        className={STATUS_COLORS[contract.status] ?? ""}
                      >
                        {contract.status}
                      </Badge>
                    </TableCell>
                    <TableCell className="text-right font-medium">
                      {contract.amount != null
                        ? `${contract.amount} ${contract.currency}`
                        : "\u2014"}
                    </TableCell>
                    <TableCell className="text-muted-foreground">
                      {formatDate(contract.sent_at)}
                    </TableCell>
                    <TableCell className="text-muted-foreground">
                      {formatDate(contract.signed_at)}
                    </TableCell>
                    <TableCell className="text-muted-foreground">
                      {formatDate(contract.verified_at)}
                    </TableCell>
                    <TableCell className="text-right">
                      {contract.nudge_count}
                    </TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>
          )}
        </TabsContent>
      </Tabs>
    </div>
  );
}
