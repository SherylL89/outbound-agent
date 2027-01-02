"use client";

import { useSWRConfig } from "swr";
import { useState, useEffect, useMemo } from "react";
import { LoadError } from "@/components/crm/load-error";
import Link from "next/link";
import { useActions } from "@/lib/hooks/use-actions";
import { useCreator, useCreators } from "@/lib/hooks/use-creators";
import { apiFetch } from "@/lib/api";
import { STATUS_COLORS, WORKFLOW_STAGE_COLORS, WORKFLOW_STAGE_LABELS } from "@/lib/constants";
import type { Action, Creator } from "@/lib/types";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Skeleton } from "@/components/ui/skeleton";
import { OwnerFilter } from "@/components/crm/owner-filter";
import {
  Dialog,
  DialogContent,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";

const FILTERS = ["pending", "all", "approved", "sent"] as const;
type Filter = (typeof FILTERS)[number];

function formatDate(value: string | null): string {
  if (!value) return "\u2014";
  return new Date(value).toLocaleString();
}

function CreatorContext({ creatorId }: { creatorId: string }) {
  const { data: creator } = useCreator(creatorId) as {
    data: (Creator & { actions?: Action[] }) | undefined;
  };

  if (!creator) return null;
  const stage = creator.workflow_stage ?? creator.stage;

  return (
    <div className="rounded-xl border bg-muted p-5 mb-5 space-y-2">
      <div className="flex items-center justify-between">
        <Link
          href={`/contacts/${creator.id}`}
          className="text-sm font-medium text-forest hover:underline"
        >
          {creator.name}
        </Link>
        <Badge
          variant="secondary"
          className={`text-xs ${WORKFLOW_STAGE_COLORS[stage] ?? ""}`}
        >
          {WORKFLOW_STAGE_LABELS[stage] ?? stage.replace(/_/g, " ")}
        </Badge>
      </div>
      <p className="text-xs text-muted-foreground">{creator.email}</p>
      <div className="flex flex-wrap items-center gap-4 text-xs text-muted-foreground">
        <span>{creator.sent_count} emails sent</span>
        {creator.owner && <span>Owner: {creator.owner}</span>}
        <span>Next: {creator.next_action}</span>
      </div>
    </div>
  );
}

export default function InboxPage() {
  const { mutate: globalMutate } = useSWRConfig();
  const [filter, setFilter] = useState<Filter>("pending");
  const [ownerFilter, setOwnerFilter] = useState("all");
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const [approving, setApproving] = useState(false);
  const [failedApproval, setFailedApproval] = useState<string | null>(null);
  const [confirmingAction, setConfirmingAction] = useState<Action | null>(null);

  const { data, isLoading, error, mutate } = useActions(
    filter === "all" ? undefined : filter,
  );

  // Fetch all creators to build owner map for filtering
  const { data: allCreators } = useCreators();
  const creatorMap = useMemo(() => {
    const map = new Map<string, Creator>();
    if (allCreators) {
      for (const c of allCreators) {
        map.set(c.id, c);
      }
    }
    return map;
  }, [allCreators]);

  const owners = useMemo(
    () =>
      [...new Set((allCreators ?? []).map((c) => c.owner).filter(Boolean))] as string[],
    [allCreators],
  );

  const allActions: Action[] = data ?? [];

  // Filter by owner (match action.creator → creator.owner)
  const actions = useMemo(() => {
    if (ownerFilter === "all") return allActions;
    return allActions.filter((a) => {
      const creator = creatorMap.get(a.creator);
      return creator?.owner === ownerFilter;
    });
  }, [allActions, ownerFilter, creatorMap]);

  useEffect(() => {
    if (actions.length === 0) {
      setSelectedId(null);
      return;
    }
    if (!selectedId || !actions.find((a) => a.id === selectedId)) {
      setSelectedId(actions[0].id);
    }
  }, [actions, selectedId]);

  const selected = actions.find((a) => a.id === selectedId) ?? null;

  async function handleApprove(actionId: string) {
    setApproving(true);
    setFailedApproval(null);
    setConfirmingAction(null);
    try {
      await apiFetch(`/api/pilot/actions/${actionId}/approve`, {
        method: "POST",
        body: JSON.stringify({ actor: "dashboard" }),
      });
      await Promise.all([
        mutate(),
        globalMutate(
          (key) => typeof key === "string" &&
            (key.startsWith("/api/pilot/creators") || key === "/api/pilot/summary"),
          undefined,
          { revalidate: true },
        ),
      ]);
    } catch {
      setFailedApproval(actionId);
    } finally {
      setApproving(false);
    }
  }

  return (
    <div className="space-y-8">
      <div>
        <h1 className="page-title">Inbox</h1>
        <p className="mt-2 text-sm text-muted-foreground">
          Review and approve AI-generated outreach drafts.
        </p>
      </div>

      {/* Filter bar */}
      <div className="flex flex-wrap items-center gap-4">
        <div className="flex flex-wrap items-center gap-2">
          {FILTERS.map((f) => (
            <button
              key={f}
              onClick={() => setFilter(f)}
              aria-pressed={filter === f}
              className="rounded-full border px-4 py-2 text-sm font-medium transition-colors hover:bg-muted aria-pressed:border-foreground aria-pressed:bg-foreground aria-pressed:text-background"
            >
              {f.charAt(0).toUpperCase() + f.slice(1)}
            </button>
          ))}
        </div>
        <OwnerFilter
          owners={owners}
          value={ownerFilter}
          onChange={setOwnerFilter}
        />
      </div>

      {/* Split view */}
      {error && <LoadError resource="actions" retry={mutate} />}

      {error && !data ? null : isLoading ? (
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          <div className="col-span-1 space-y-3">
            {Array.from({ length: 6 }).map((_, i) => (
              <Skeleton key={i} className="h-20 w-full rounded-lg" />
            ))}
          </div>
          <div className="min-w-0 lg:col-span-2 [overflow-wrap:anywhere]">
            <Skeleton className="h-96 w-full rounded-lg" />
          </div>
        </div>
      ) : actions.length === 0 ? (
        <p className="text-sm text-muted-foreground">
          No {filter === "all" ? "" : filter + " "}actions found
          {ownerFilter !== "all" ? ` for ${ownerFilter}` : ""}.
        </p>
      ) : (
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          {/* Left: action list */}
          <div className="col-span-1 space-y-3 max-h-64 lg:max-h-[calc(100dvh-240px)] overflow-y-auto p-1">
            {actions.map((action) => (
              <button
                key={action.id}
                aria-pressed={action.id === selectedId}
                className="w-full space-y-2 rounded-xl border bg-card p-4 text-left transition-colors hover:border-forest/50 aria-pressed:border-forest aria-pressed:bg-forest/5 aria-pressed:ring-1 aria-pressed:ring-forest"
                onClick={() => setSelectedId(action.id)}
              >
                <span className="flex items-center justify-between gap-2">
                  <span className="text-sm font-medium truncate">
                    {creatorMap.get(action.creator)?.name ?? action.creator}
                  </span>
                  <Badge
                    variant="secondary"
                    className={STATUS_COLORS[action.status] ?? ""}
                  >
                    {action.status}
                  </Badge>
                </span>
                <span className="flex items-center justify-between gap-2 text-xs text-muted-foreground">
                  <span>{action.kind.replace(/_/g, " ")}</span>
                  <span>{formatDate(action.created_at)}</span>
                </span>
              </button>
            ))}
          </div>

          {/* Right: action detail with creator context */}
          <div className="min-w-0 lg:col-span-2 [overflow-wrap:anywhere]">
            {selected ? (
              <div>
                {/* Creator context */}
                <CreatorContext creatorId={selected.creator} />

                <Card className="rounded-2xl">
                  <CardHeader>
                    <div className="flex items-center justify-between">
                      <CardTitle className="text-lg">Action Detail</CardTitle>
                      <Badge
                        variant="secondary"
                        className={STATUS_COLORS[selected.status] ?? ""}
                      >
                        {selected.status}
                      </Badge>
                    </div>
                  </CardHeader>
                  <CardContent className="space-y-4">
                    <div className="grid grid-cols-2 gap-4 text-sm">
                      <div>
                        <span className="text-muted-foreground">Contact</span>
                        <p className="font-medium">
                          <Link
                            href={`/contacts/${selected.creator}`}
                            className="text-forest hover:underline"
                          >
                            {creatorMap.get(selected.creator)?.name ?? selected.creator}
                          </Link>
                        </p>
                      </div>
                      <div>
                        <span className="text-muted-foreground">Kind</span>
                        <p className="font-medium">
                          {selected.kind.replace(/_/g, " ")}
                        </p>
                      </div>
                      <div>
                        <span className="text-muted-foreground">Version</span>
                        <p className="font-medium">{selected.version}</p>
                      </div>
                      <div>
                        <span className="text-muted-foreground">Created</span>
                        <p className="font-medium">
                          {formatDate(selected.created_at)}
                        </p>
                      </div>
                    </div>

                    {/* Email Preview */}
                    {(() => {
                      try {
                        const p = JSON.parse(selected.payload);
                        return (
                          <div className="rounded-xl border overflow-hidden">
                            <div className="border-b bg-muted/30 px-4 py-3 space-y-1 text-sm">
                              <div className="flex gap-2">
                                <span className="text-muted-foreground w-14 shrink-0">
                                  To:
                                </span>
                                <span className="font-medium">{p.to}</span>
                              </div>
                              <div className="flex gap-2">
                                <span className="text-muted-foreground w-14 shrink-0">
                                  From:
                                </span>
                                <span>{p.from}</span>
                              </div>
                              <div className="flex gap-2">
                                <span className="text-muted-foreground w-14 shrink-0">
                                  Subject:
                                </span>
                                <span className="font-semibold">
                                  {p.subject}
                                </span>
                              </div>
                            </div>
                            <div className="px-4 py-4 text-sm whitespace-pre-wrap leading-relaxed max-h-[300px] overflow-y-auto">
                              {p.body}
                            </div>
                          </div>
                        );
                      } catch {
                        return (
                          <div>
                            <span className="text-sm text-muted-foreground">
                              Payload
                            </span>
                            <pre className="mt-1 whitespace-pre-wrap rounded-xl border bg-muted p-4 text-sm font-mono max-h-[400px] overflow-y-auto">
                              <code>{selected.payload}</code>
                            </pre>
                          </div>
                        );
                      }
                    })()}

                    {/* Approve button */}
                    {selected.status === "pending" && (
                      <div className="flex items-center justify-end gap-2 pt-2">
                        {failedApproval === selected.id && (
                          <span role="alert" className="text-xs text-red-600">Failed to approve action.</span>
                        )}
                        <button
                          onClick={() => setConfirmingAction(selected)}
                          disabled={approving}
                          className="primary-action"
                        >
                          {approving ? "Approving\u2026" : "Approve"}
                        </button>
                      </div>
                    )}
                  </CardContent>
                </Card>
              </div>
            ) : (
              <p className="text-sm text-muted-foreground">
                Select an action to view details.
              </p>
            )}
          </div>
        </div>
      )}

      {/* Approval confirmation dialog */}
      <Dialog
        open={confirmingAction !== null}
        onOpenChange={(o) => !o && setConfirmingAction(null)}
      >
        <DialogContent>
          <DialogHeader>
            <DialogTitle>Confirm Approval</DialogTitle>
          </DialogHeader>
          {confirmingAction && (() => {
            let parsed: Record<string, string> | null = null;
            try { parsed = JSON.parse(confirmingAction.payload); } catch { /* not JSON */ }
            const creatorName = creatorMap.get(confirmingAction.creator)?.name ?? confirmingAction.creator;
            return (
              <div className="space-y-4">
                <p className="text-sm text-muted-foreground">
                  You are about to approve the following action. Please confirm you have reviewed the content.
                </p>
                <div className="rounded-lg border bg-muted/30 px-4 py-3 space-y-1 text-sm">
                  <div className="flex gap-2">
                    <span className="text-muted-foreground w-16 shrink-0">Contact:</span>
                    <span className="font-medium">{creatorName}</span>
                  </div>
                  <div className="flex gap-2">
                    <span className="text-muted-foreground w-16 shrink-0">Kind:</span>
                    <span>{confirmingAction.kind.replace(/_/g, " ")}</span>
                  </div>
                  {parsed?.subject && (
                    <div className="flex gap-2">
                      <span className="text-muted-foreground w-16 shrink-0">Subject:</span>
                      <span className="font-semibold">{parsed.subject}</span>
                    </div>
                  )}
                  {parsed?.to && (
                    <div className="flex gap-2">
                      <span className="text-muted-foreground w-16 shrink-0">To:</span>
                      <span>{parsed.to}</span>
                    </div>
                  )}
                  <div className="flex gap-2">
                    <span className="text-muted-foreground w-16 shrink-0">Version:</span>
                    <span>v{confirmingAction.version} · {confirmingAction.hash.slice(0, 12)}</span>
                  </div>
                </div>
                {failedApproval === confirmingAction.id && (
                  <p role="alert" className="text-xs text-red-600">Failed to approve action.</p>
                )}
                <div className="flex justify-end gap-2">
                  <button
                    type="button"
                    onClick={() => setConfirmingAction(null)}
                    className="rounded-lg px-4 py-2 text-sm text-muted-foreground hover:bg-muted"
                  >
                    Cancel
                  </button>
                  <button
                    type="button"
                    onClick={() => handleApprove(confirmingAction.id)}
                    disabled={approving}
                    className="primary-action disabled:opacity-50"
                  >
                    {approving ? "Approving\u2026" : "Yes, Approve"}
                  </button>
                </div>
              </div>
            );
          })()}
        </DialogContent>
      </Dialog>
    </div>
  );
}
