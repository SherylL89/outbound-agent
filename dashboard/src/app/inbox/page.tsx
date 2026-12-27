"use client";

import { useState, useEffect, useMemo } from "react";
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

  return (
    <div className="rounded-xl border bg-muted/30 p-3 mb-4 space-y-1">
      <div className="flex items-center justify-between">
        <Link
          href={`/contacts/${creator.id}`}
          className="text-sm font-medium text-forest hover:underline"
        >
          {creator.name}
        </Link>
        <Badge
          variant="secondary"
          className={`text-[10px] ${WORKFLOW_STAGE_COLORS[creator.stage] ?? ""}`}
        >
          {WORKFLOW_STAGE_LABELS[creator.stage] ?? creator.stage.replace(/_/g, " ")}
        </Badge>
      </div>
      <p className="text-xs text-muted-foreground">{creator.email}</p>
      <div className="flex items-center gap-4 text-xs text-muted-foreground">
        <span>{creator.sent_count} emails sent</span>
        {creator.owner && <span>Owner: {creator.owner}</span>}
        <span>Next: {creator.next_action}</span>
      </div>
    </div>
  );
}

export default function InboxPage() {
  const [filter, setFilter] = useState<Filter>("pending");
  const [ownerFilter, setOwnerFilter] = useState("all");
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const [approving, setApproving] = useState(false);

  const { data, isLoading, mutate } = useActions(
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
    try {
      await apiFetch(`/api/pilot/actions/${actionId}/approve`, {
        method: "POST",
        body: JSON.stringify({ actor: "dashboard" }),
      });
      await mutate();
    } catch (err) {
      console.error("Failed to approve action:", err);
    } finally {
      setApproving(false);
    }
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-semibold tracking-tight">Inbox</h1>
        <p className="mt-1 text-sm text-muted-foreground">
          Review and approve AI-generated outreach drafts.
        </p>
      </div>

      {/* Filter bar */}
      <div className="flex items-center gap-4">
        <div className="flex items-center gap-2">
          {FILTERS.map((f) => (
            <button
              key={f}
              onClick={() => setFilter(f)}
              className="rounded-full px-4 py-1.5 text-sm font-medium transition-colors"
              style={
                filter === f
                  ? { background: "var(--lime)", color: "var(--on-lime)" }
                  : {
                      background: "var(--muted)",
                      color: "var(--muted-foreground)",
                      border: "1px solid var(--border)",
                    }
              }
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
      {isLoading ? (
        <div className="grid grid-cols-3 gap-6">
          <div className="col-span-1 space-y-3">
            {Array.from({ length: 6 }).map((_, i) => (
              <Skeleton key={i} className="h-20 w-full rounded-lg" />
            ))}
          </div>
          <div className="col-span-2">
            <Skeleton className="h-96 w-full rounded-lg" />
          </div>
        </div>
      ) : actions.length === 0 ? (
        <p className="text-sm text-muted-foreground">
          No {filter === "all" ? "" : filter + " "}actions found
          {ownerFilter !== "all" ? ` for ${ownerFilter}` : ""}.
        </p>
      ) : (
        <div className="grid grid-cols-3 gap-6">
          {/* Left: action list */}
          <div className="col-span-1 space-y-2 max-h-[calc(100vh-220px)] overflow-y-auto pr-1">
            {actions.map((action) => (
              <div
                key={action.id}
                className="cursor-pointer rounded-xl border p-3 space-y-1 transition-all"
                style={
                  action.id === selectedId
                    ? {
                        borderColor: "var(--lime)",
                        borderWidth: 2,
                        background: "var(--muted)",
                      }
                    : undefined
                }
                onClick={() => setSelectedId(action.id)}
              >
                <div className="flex items-center justify-between">
                  <span className="text-sm font-medium truncate">
                    {action.creator}
                  </span>
                  <Badge
                    variant="secondary"
                    className={STATUS_COLORS[action.status] ?? ""}
                  >
                    {action.status}
                  </Badge>
                </div>
                <div className="flex items-center justify-between text-xs text-muted-foreground">
                  <span>{action.kind.replace(/_/g, " ")}</span>
                  <span>{formatDate(action.created_at)}</span>
                </div>
              </div>
            ))}
          </div>

          {/* Right: action detail with creator context */}
          <div className="col-span-2">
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
                            {selected.creator}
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
                      <div className="flex justify-end pt-2">
                        <button
                          onClick={() => handleApprove(selected.id)}
                          disabled={approving}
                          className="rounded-full px-5 py-2 text-sm font-medium transition-colors disabled:opacity-50"
                          style={{
                            background: "var(--lime)",
                            color: "var(--on-lime)",
                          }}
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
    </div>
  );
}
