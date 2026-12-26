"use client";

import useSWR from "swr";
import { fetcher } from "@/lib/api";
import type { Summary } from "@/lib/types";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Users, Inbox, HandshakeIcon, Calendar } from "lucide-react";
import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  Tooltip,
  ResponsiveContainer,
  Cell,
} from "recharts";
import Link from "next/link";

const STAGE_CHART_COLORS: Record<string, string> = {
  outreach: "#3b82f6",
  reply_received: "#22c55e",
  review_needed: "#eab308",
  closed: "#6b7280",
  sequence_complete_no_reply: "#94a3b8",
  paused_ooo: "#f97316",
};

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
    <Card className={href ? "transition-colors hover:border-primary/50" : ""}>
      <CardHeader className="flex flex-row items-center justify-between pb-2">
        <CardTitle className="text-sm font-medium text-muted-foreground">
          {title}
        </CardTitle>
        <Icon className="h-4 w-4 text-muted-foreground" />
      </CardHeader>
      <CardContent>
        <div className="text-2xl font-bold">{value}</div>
      </CardContent>
    </Card>
  );
  return href ? <Link href={href}>{content}</Link> : content;
}

export default function OverviewPage() {
  const { data, isLoading } = useSWR<Summary>("/api/pilot/summary", fetcher, {
    refreshInterval: 10000,
  });

  if (isLoading || !data) {
    return (
      <div className="space-y-6">
        <h2 className="text-2xl font-bold">Overview</h2>
        <div className="grid grid-cols-4 gap-4">
          {[1, 2, 3, 4].map((i) => (
            <Card key={i}>
              <CardContent className="pt-6">
                <div className="h-8 w-24 animate-pulse rounded bg-muted" />
              </CardContent>
            </Card>
          ))}
        </div>
      </div>
    );
  }

  const stageData = Object.entries(data.stages).map(([name, count]) => ({
    name: name.replace(/_/g, " "),
    count,
    key: name,
  }));

  const pendingCount = data.pending_decisions.length;

  return (
    <div className="space-y-6">
      <h2 className="text-2xl font-bold">Overview</h2>

      <div className="grid grid-cols-4 gap-4">
        <StatCard title="Total Creators" value={data.creator_count} icon={Users} href="/creators" />
        <StatCard title="Pending Decisions" value={pendingCount} icon={Inbox} href="/actions" />
        <StatCard title="Milestones" value={data.milestones.length} icon={HandshakeIcon} />
        <StatCard
          title="Next Actions Due"
          value={data.next_actions.filter((a) => a.due).length}
          icon={Calendar}
        />
      </div>

      <div className="grid grid-cols-2 gap-6">
        <Card>
          <CardHeader>
            <CardTitle>Stage Distribution</CardTitle>
          </CardHeader>
          <CardContent>
            {stageData.length === 0 ? (
              <p className="text-sm text-muted-foreground">No creators yet. Use the Simulator to generate data.</p>
            ) : (
              <ResponsiveContainer width="100%" height={300}>
                <BarChart data={stageData} layout="vertical">
                  <XAxis type="number" />
                  <YAxis type="category" dataKey="name" width={180} fontSize={12} />
                  <Tooltip />
                  <Bar dataKey="count" radius={[0, 4, 4, 0]}>
                    {stageData.map((entry) => (
                      <Cell
                        key={entry.key}
                        fill={STAGE_CHART_COLORS[entry.key] || "#6b7280"}
                      />
                    ))}
                  </Bar>
                </BarChart>
              </ResponsiveContainer>
            )}
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>Pending Decisions</CardTitle>
          </CardHeader>
          <CardContent>
            {data.pending_decisions.length === 0 ? (
              <p className="text-sm text-muted-foreground">No pending decisions</p>
            ) : (
              <div className="space-y-2">
                {data.pending_decisions.slice(0, 8).map((d) => (
                  <div
                    key={d.id}
                    className="flex items-center justify-between rounded-md border px-3 py-2 text-sm"
                  >
                    <div>
                      <span className="font-medium">{d.creator}</span>
                      <span className="mx-2 text-muted-foreground">&middot;</span>
                      <span className="text-muted-foreground">{d.kind}</span>
                    </div>
                    <Badge variant="outline">{d.status}</Badge>
                  </div>
                ))}
              </div>
            )}
          </CardContent>
        </Card>
      </div>

      <Card>
        <CardHeader>
          <CardTitle>Next Actions</CardTitle>
        </CardHeader>
        <CardContent>
          {data.next_actions.length === 0 ? (
            <p className="text-sm text-muted-foreground">No upcoming actions</p>
          ) : (
            <table className="w-full text-sm">
              <thead>
                <tr className="border-b text-left text-muted-foreground">
                  <th className="pb-2 font-medium">Creator</th>
                  <th className="pb-2 font-medium">Action</th>
                  <th className="pb-2 font-medium">Due</th>
                </tr>
              </thead>
              <tbody>
                {data.next_actions.slice(0, 10).map((a, i) => (
                  <tr key={i} className="border-b last:border-0">
                    <td className="py-2 font-medium">
                      <Link href={`/creators/${a.creator}`} className="hover:underline">
                        {a.creator}
                      </Link>
                    </td>
                    <td className="py-2 text-muted-foreground">{a.action}</td>
                    <td className="py-2 text-muted-foreground">
                      {a.due ? new Date(a.due).toLocaleDateString() : "—"}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </CardContent>
      </Card>
    </div>
  );
}
