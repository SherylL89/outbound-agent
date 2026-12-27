"use client";

import { useState, useEffect } from "react";
import Link from "next/link";
import { useActions } from "@/lib/hooks/use-actions";
import { apiFetch } from "@/lib/api";
import { STATUS_COLORS } from "@/lib/constants";
import type { Action } from "@/lib/types";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Skeleton } from "@/components/ui/skeleton";

const FILTERS = ["pending", "all", "approved", "sent"] as const;
type Filter = (typeof FILTERS)[number];

function formatDate(value: string | null): string {
  if (!value) return "\u2014";
  return new Date(value).toLocaleString();
}

export default function ActionsPage() {
  const [filter, setFilter] = useState<Filter>("pending");
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const [approving, setApproving] = useState(false);

  const { data, isLoading, mutate } = useActions(
    filter === "all" ? undefined : filter,
  );

  const actions: Action[] = data ?? [];

  // Reset selection when the list changes and selected action is no longer present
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
        <p className="mt-1 text-sm text-muted-foreground">Review and approve AI-generated outreach drafts.</p>
      </div>

      {/* Filter bar */}
      <div className="flex items-center gap-2">
        {FILTERS.map((f) => (
          <Button
            key={f}
            variant={filter === f ? "default" : "outline"}
            size="sm"
            onClick={() => setFilter(f)}
          >
            {f.charAt(0).toUpperCase() + f.slice(1)}
          </Button>
        ))}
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
          No {filter === "all" ? "" : filter + " "}actions found.
        </p>
      ) : (
        <div className="grid grid-cols-3 gap-6">
          {/* Left: action list */}
          <div className="col-span-1 space-y-2 max-h-[calc(100vh-220px)] overflow-y-auto pr-1">
            {actions.map((action) => (
              <Card
                key={action.id}
                className="cursor-pointer transition-colors"
                style={action.id === selectedId
                  ? { boxShadow: "0 0 0 2px rgba(214,242,75,0.5)", background: "var(--muted)" }
                  : undefined
                }
                onClick={() => setSelectedId(action.id)}
              >
                <CardContent className="p-3 space-y-1">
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
                </CardContent>
              </Card>
            ))}
          </div>

          {/* Right: action detail */}
          <div className="col-span-2">
            {selected ? (
              <Card>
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
                      <span className="text-muted-foreground">Creator</span>
                      <p className="font-medium">
                        <Link
                          href={`/creators/${selected.creator}`}
                          className="hover:underline"
                          style={{ color: "#1f6b45" }}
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
                    {selected.approved_by && (
                      <div>
                        <span className="text-muted-foreground">
                          Approved By
                        </span>
                        <p className="font-medium">{selected.approved_by}</p>
                      </div>
                    )}
                    {selected.approved_at && (
                      <div>
                        <span className="text-muted-foreground">
                          Approved At
                        </span>
                        <p className="font-medium">
                          {formatDate(selected.approved_at)}
                        </p>
                      </div>
                    )}
                  </div>

                  {/* Email Preview */}
                  {(() => {
                    try {
                      const p = JSON.parse(selected.payload);
                      return (
                        <div className="rounded-lg border bg-muted/30">
                          <div className="border-b px-4 py-3 space-y-1 text-sm">
                            <div className="flex gap-2">
                              <span className="text-muted-foreground w-14 shrink-0">To:</span>
                              <span className="font-medium">{p.to}</span>
                            </div>
                            <div className="flex gap-2">
                              <span className="text-muted-foreground w-14 shrink-0">From:</span>
                              <span>{p.from}</span>
                            </div>
                            <div className="flex gap-2">
                              <span className="text-muted-foreground w-14 shrink-0">Subject:</span>
                              <span className="font-semibold">{p.subject}</span>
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
                          <span className="text-sm text-muted-foreground">Payload</span>
                          <pre className="mt-1 whitespace-pre-wrap rounded-md border bg-muted p-4 text-sm font-mono max-h-[400px] overflow-y-auto">
                            <code>{selected.payload}</code>
                          </pre>
                        </div>
                      );
                    }
                  })()}

                  {/* Approve button */}
                  {selected.status === "pending" && (
                    <div className="flex justify-end pt-2">
                      <Button
                        onClick={() => handleApprove(selected.id)}
                        disabled={approving}
                      >
                        {approving ? "Approving\u2026" : "Approve"}
                      </Button>
                    </div>
                  )}
                </CardContent>
              </Card>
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
