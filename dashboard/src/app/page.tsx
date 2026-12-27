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
  outreach: "#d6f24b",
  reply_received: "#1f6b45",
  review_needed: "#eab308",
  closed: "#5a6052",
  sequence_complete_no_reply: "#a9af9e",
  paused_ooo: "#e8e8e1",
};

function StatCard({
  title,
  value,
  icon: Icon,
  href,
  accent,
}: {
  title: string;
  value: number | string;
  icon: React.ElementType;
  href?: string;
  accent?: boolean;
}) {
  const content = (
    <Card
      className="transition-all hover:shadow-md"
      style={{
        cursor: href ? "pointer" : undefined,
        borderRadius: "16px",
        border: "1px solid #e8e8e1",
      }}
    >
      <CardHeader className="flex flex-row items-center justify-between pb-2">
        <CardTitle className="text-xs font-medium" style={{ color: "#5a6052" }}>
          {title}
        </CardTitle>
        <div
          className="rounded-lg p-2"
          style={{
            background: accent ? "rgba(214,242,75,0.15)" : "#f5f5f1",
          }}
        >
          <Icon
            className="h-4 w-4"
            style={{ color: accent ? "#1f6b45" : "#5a6052" }}
          />
        </div>
      </CardHeader>
      <CardContent>
        <div
          className="text-3xl font-semibold tracking-tight"
          style={{ color: "#10130c" }}
        >
          {value}
        </div>
      </CardContent>
    </Card>
  );
  return href ? <Link href={href}>{content}</Link> : content;
}

function SkeletonCard() {
  return (
    <Card style={{ borderRadius: "16px", border: "1px solid #e8e8e1" }}>
      <CardContent className="pt-6">
        <div className="space-y-3">
          <div className="h-3 w-20 animate-pulse rounded bg-muted" />
          <div className="h-8 w-16 animate-pulse rounded bg-muted" />
        </div>
      </CardContent>
    </Card>
  );
}

export default function OverviewPage() {
  const { data, isLoading } = useSWR<Summary>("/api/pilot/summary", fetcher, {
    refreshInterval: 10000,
  });

  if (isLoading || !data) {
    return (
      <div className="space-y-8">
        <div>
          <h1 className="text-2xl font-semibold tracking-tight" style={{ color: "#10130c" }}>
            Overview
          </h1>
          <p className="mt-1 text-sm" style={{ color: "#5a6052" }}>
            Monitor your creator outreach pipeline at a glance.
          </p>
        </div>
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
          {[1, 2, 3, 4].map((i) => (
            <SkeletonCard key={i} />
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
    <div className="space-y-8">
      <div>
        <h1 className="text-2xl font-semibold tracking-tight" style={{ color: "#10130c" }}>
          Overview
        </h1>
        <p className="mt-1 text-sm" style={{ color: "#5a6052" }}>
          Monitor your creator outreach pipeline at a glance.
        </p>
      </div>

      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <StatCard title="Total Creators" value={data.creator_count} icon={Users} href="/creators" accent />
        <StatCard title="Pending Decisions" value={pendingCount} icon={Inbox} href="/actions" accent />
        <StatCard title="Milestones" value={data.milestones.length} icon={HandshakeIcon} />
        <StatCard
          title="Next Actions Due"
          value={data.next_actions.filter((a) => a.due).length}
          icon={Calendar}
        />
      </div>

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        <Card style={{ borderRadius: "16px", border: "1px solid #e8e8e1" }}>
          <CardHeader>
            <CardTitle className="text-base font-semibold" style={{ color: "#10130c" }}>
              Stage Distribution
            </CardTitle>
          </CardHeader>
          <CardContent>
            {stageData.length === 0 ? (
              <div className="flex h-[200px] items-center justify-center">
                <p className="text-sm" style={{ color: "#5a6052" }}>
                  No creators yet. Use the{" "}
                  <Link
                    href="/simulator"
                    className="font-medium underline underline-offset-2"
                    style={{ color: "#1f6b45" }}
                  >
                    Simulator
                  </Link>{" "}
                  to generate data.
                </p>
              </div>
            ) : (
              <ResponsiveContainer width="100%" height={300}>
                <BarChart data={stageData} layout="vertical">
                  <XAxis type="number" tick={{ fontSize: 12, fill: "#5a6052" }} />
                  <YAxis
                    type="category"
                    dataKey="name"
                    width={180}
                    tick={{ fontSize: 12, fill: "#5a6052" }}
                  />
                  <Tooltip
                    contentStyle={{
                      background: "#10130c",
                      border: "none",
                      borderRadius: "12px",
                      color: "#eef0e8",
                      fontSize: "13px",
                    }}
                  />
                  <Bar dataKey="count" radius={[0, 6, 6, 0]}>
                    {stageData.map((entry) => (
                      <Cell
                        key={entry.key}
                        fill={STAGE_CHART_COLORS[entry.key] || "#5a6052"}
                      />
                    ))}
                  </Bar>
                </BarChart>
              </ResponsiveContainer>
            )}
          </CardContent>
        </Card>

        <Card style={{ borderRadius: "16px", border: "1px solid #e8e8e1" }}>
          <CardHeader>
            <CardTitle className="text-base font-semibold" style={{ color: "#10130c" }}>
              Pending Decisions
            </CardTitle>
          </CardHeader>
          <CardContent>
            {data.pending_decisions.length === 0 ? (
              <div className="flex h-[200px] items-center justify-center">
                <p className="text-sm" style={{ color: "#5a6052" }}>No pending decisions</p>
              </div>
            ) : (
              <div className="space-y-2">
                {data.pending_decisions.slice(0, 8).map((d) => (
                  <div
                    key={d.id}
                    className="flex items-center justify-between px-3 py-2.5 text-sm transition-colors"
                    style={{
                      borderRadius: "10px",
                      border: "1px solid #e8e8e1",
                      background: "#ffffff",
                    }}
                  >
                    <div className="flex items-center gap-2">
                      <span className="font-medium" style={{ color: "#10130c" }}>{d.creator}</span>
                      <span style={{ color: "#5a6052" }}>{d.kind}</span>
                    </div>
                    <Badge variant="outline" style={{ borderColor: "#e8e8e1", color: "#5a6052" }}>
                      {d.status}
                    </Badge>
                  </div>
                ))}
              </div>
            )}
          </CardContent>
        </Card>
      </div>

      <Card style={{ borderRadius: "16px", border: "1px solid #e8e8e1" }}>
        <CardHeader>
          <CardTitle className="text-base font-semibold" style={{ color: "#10130c" }}>
            Next Actions
          </CardTitle>
        </CardHeader>
        <CardContent>
          {data.next_actions.length === 0 ? (
            <div className="flex h-[100px] items-center justify-center">
              <p className="text-sm" style={{ color: "#5a6052" }}>No upcoming actions</p>
            </div>
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full text-sm">
                <thead>
                  <tr style={{ borderBottom: "1px solid #e8e8e1" }} className="text-left">
                    <th className="pb-3 font-medium" style={{ color: "#5a6052" }}>Creator</th>
                    <th className="pb-3 font-medium" style={{ color: "#5a6052" }}>Action</th>
                    <th className="pb-3 font-medium" style={{ color: "#5a6052" }}>Due</th>
                  </tr>
                </thead>
                <tbody>
                  {data.next_actions.slice(0, 10).map((a, i) => (
                    <tr key={i} style={{ borderBottom: "1px solid #e8e8e1" }}>
                      <td className="py-3 font-medium">
                        <Link
                          href={`/creators/${a.creator}`}
                          className="hover:underline"
                          style={{ color: "#1f6b45" }}
                        >
                          {a.creator}
                        </Link>
                      </td>
                      <td className="py-3" style={{ color: "#5a6052" }}>{a.action}</td>
                      <td className="py-3" style={{ color: "#5a6052" }}>
                        {a.due ? new Date(a.due).toLocaleDateString() : "—"}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </CardContent>
      </Card>
    </div>
  );
}
