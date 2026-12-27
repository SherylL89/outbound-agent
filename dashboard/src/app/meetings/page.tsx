"use client";

import useSWR from "swr";
import { fetcher } from "@/lib/api";
import type { Meeting } from "@/lib/types";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Skeleton } from "@/components/ui/skeleton";
import Link from "next/link";

const STATUS_BADGE: Record<string, string> = {
  proposed: "bg-blue-100 text-blue-800",
  confirmed: "bg-green-100 text-green-800",
  completed: "bg-emerald-100 text-emerald-800",
  no_show: "bg-red-100 text-red-800",
  rescheduled: "bg-orange-100 text-orange-800",
  cancelled: "bg-gray-100 text-gray-800",
};

function fmt(d: string | null) {
  if (!d) return "—";
  return new Date(d).toLocaleDateString();
}

export default function MeetingsPage() {
  const { data, isLoading } = useSWR<Meeting[]>(
    "/api/meetings/pending",
    fetcher,
    { refreshInterval: 10000 },
  );

  if (isLoading || !data) {
    return (
      <div className="space-y-6">
        <div>
          <h1 className="text-2xl font-semibold tracking-tight">Meetings</h1>
          <p className="mt-1 text-sm text-muted-foreground">Schedule, track, and follow up on creator meetings.</p>
        </div>
        <div className="space-y-3">
          {[1, 2, 3].map((i) => (
            <Skeleton key={i} className="h-16 w-full rounded-md" />
          ))}
        </div>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <h2 className="text-2xl font-bold">Meetings</h2>

      {data.length === 0 ? (
        <Card>
          <CardContent className="pt-6">
            <p className="text-sm text-muted-foreground">No pending meetings</p>
          </CardContent>
        </Card>
      ) : (
        <div className="space-y-3">
          {data.map((m) => (
            <Card key={m.id}>
              <CardContent className="flex items-center justify-between py-4">
                <div className="space-y-1">
                  <Link
                    href={`/creators/${m.creator}`}
                    className="font-medium hover:underline"
                  >
                    {m.creator}
                  </Link>
                  <div className="flex items-center gap-3 text-sm text-muted-foreground">
                    <span>Proposed: {fmt(m.proposed_at)}</span>
                    {m.confirmed_slot && (
                      <span>Confirmed: {fmt(m.confirmed_slot)}</span>
                    )}
                    {m.completed_at && (
                      <span>Completed: {fmt(m.completed_at)}</span>
                    )}
                    {m.reschedule_count > 0 && (
                      <span>Reschedules: {m.reschedule_count}</span>
                    )}
                  </div>
                  {m.outcome && (
                    <p className="text-sm text-muted-foreground">
                      Outcome: {m.outcome}
                    </p>
                  )}
                </div>
                <div className="flex items-center gap-2">
                  {m.pricing_discussed === 1 && (
                    <Badge variant="outline">Pricing discussed</Badge>
                  )}
                  <Badge
                    className={STATUS_BADGE[m.status] || "bg-gray-100 text-gray-800"}
                  >
                    {m.status.replace(/_/g, " ")}
                  </Badge>
                </div>
              </CardContent>
            </Card>
          ))}
        </div>
      )}
    </div>
  );
}
