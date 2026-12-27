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
        <h1 className="text-2xl font-semibold tracking-tight" style={{ color: "#10130c" }}>
          Inbox
        </h1>
        <p className="mt-1 text-sm" style={{ color: "#5a6052" }}>
          Review and approve AI-generated outreach drafts.
        </p>
      </div>

      {/* Filter bar */}
      <div className="flex items-center gap-2">
        {FILTERS.map((f) => (
          <button
            key={f}
            onClick={() => setFilter(f)}
            className="px-4 py-1.5 text-sm font-medium rounded-full transition-colors"
            style={
              filter === f
                ? { background: "#d6f24b", color: "#10130c" }
                : { background: "#f5f5f1", color: "#5a6052", border: "1px solid #e8e8e1" }
            }
          >
            {f.charAt(0).toUpperCase() + f.slice(1)}
          </button>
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
        <p className="text-sm" style={{ color: "#5a6052" }}>
          No {filter === "all" ? "" : filter + " "}actions found.
        </p>
      ) : (
        <div className="grid grid-cols-3 gap-6">
          {/* Left: action list */}
          <div className="col-span-1 space-y-2 max-h-[calc(100vh-220px)] overflow-y-auto pr-1">
            {actions.map((action) => (
              <div
                key={action.id}
                className="cursor-pointer transition-all p-3 space-y-1"
                style={{
                  borderRadius: "12px",
                  border: action.id === selectedId
                    ? "2px solid #d6f24b"
                    : "1px solid #e8e8e1",
                  background: action.id === selectedId ? "#fafaf6" : "#ffffff",
                }}
                onClick={() => setSelectedId(action.id)}
              >
                <div className="flex items-center justify-between">
                  <span className="text-sm font-medium truncate" style={{ color: "#10130c" }}>
                    {action.creator}
                  </span>
                  <Badge
                    variant="secondary"
                    className={STATUS_COLORS[action.status] ?? ""}
                  >
                    {action.status}
                  </Badge>
                </div>
                <div className="flex items-center justify-between text-xs" style={{ color: "#5a6052" }}>
                  <span>{action.kind.replace(/_/g, " ")}</span>
                  <span>{formatDate(action.created_at)}</span>
                </div>
              </div>
            ))}
          </div>

          {/* Right: action detail */}
          <div className="col-span-2">
            {selected ? (
              <Card style={{ borderRadius: "16px", border: "1px solid #e8e8e1" }}>
                <CardHeader>
                  <div className="flex items-center justify-between">
                    <CardTitle className="text-lg font-semibold" style={{ color: "#10130c" }}>
                      Action Detail
                    </CardTitle>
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
                      <span style={{ color: "#5a6052" }}>Creator</span>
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
                      <span style={{ color: "#5a6052" }}>Kind</span>
                      <p className="font-medium" style={{ color: "#10130c" }}>
                        {selected.kind.replace(/_/g, " ")}
                      </p>
                    </div>
                    <div>
                      <span style={{ color: "#5a6052" }}>Version</span>
                      <p className="font-medium" style={{ color: "#10130c" }}>{selected.version}</p>
                    </div>
                    <div>
                      <span style={{ color: "#5a6052" }}>Created</span>
                      <p className="font-medium" style={{ color: "#10130c" }}>
                        {formatDate(selected.created_at)}
                      </p>
                    </div>
                    {selected.approved_by && (
                      <div>
                        <span style={{ color: "#5a6052" }}>Approved By</span>
                        <p className="font-medium" style={{ color: "#10130c" }}>{selected.approved_by}</p>
                      </div>
                    )}
                    {selected.approved_at && (
                      <div>
                        <span style={{ color: "#5a6052" }}>Approved At</span>
                        <p className="font-medium" style={{ color: "#10130c" }}>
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
                        <div style={{ borderRadius: "12px", border: "1px solid #e8e8e1", overflow: "hidden" }}>
                          <div className="px-4 py-3 space-y-1 text-sm" style={{ borderBottom: "1px solid #e8e8e1", background: "#fafaf6" }}>
                            <div className="flex gap-2">
                              <span className="w-14 shrink-0" style={{ color: "#5a6052" }}>To:</span>
                              <span className="font-medium" style={{ color: "#10130c" }}>{p.to}</span>
                            </div>
                            <div className="flex gap-2">
                              <span className="w-14 shrink-0" style={{ color: "#5a6052" }}>From:</span>
                              <span style={{ color: "#4d5247" }}>{p.from}</span>
                            </div>
                            <div className="flex gap-2">
                              <span className="w-14 shrink-0" style={{ color: "#5a6052" }}>Subject:</span>
                              <span className="font-semibold" style={{ color: "#10130c" }}>{p.subject}</span>
                            </div>
                          </div>
                          <div className="px-4 py-4 text-sm whitespace-pre-wrap leading-relaxed max-h-[300px] overflow-y-auto" style={{ color: "#10130c" }}>
                            {p.body}
                          </div>
                        </div>
                      );
                    } catch {
                      return (
                        <div>
                          <span className="text-sm" style={{ color: "#5a6052" }}>Payload</span>
                          <pre className="mt-1 whitespace-pre-wrap p-4 text-sm font-mono max-h-[400px] overflow-y-auto" style={{ borderRadius: "12px", border: "1px solid #e8e8e1", background: "#f5f5f1" }}>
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
                        className="px-5 py-2 text-sm font-medium rounded-full transition-colors disabled:opacity-50"
                        style={{ background: "#d6f24b", color: "#10130c" }}
                      >
                        {approving ? "Approving\u2026" : "Approve"}
                      </button>
                    </div>
                  )}
                </CardContent>
              </Card>
            ) : (
              <p className="text-sm" style={{ color: "#5a6052" }}>
                Select an action to view details.
              </p>
            )}
          </div>
        </div>
      )}
    </div>
  );
}
