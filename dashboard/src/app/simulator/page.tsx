"use client";

import { useSWRConfig } from "swr";
import { useState } from "react";
import { apiFetch } from "@/lib/api";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Badge } from "@/components/ui/badge";
import { Switch } from "@/components/ui/switch";
import { Slider } from "@/components/ui/slider";
import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  Tooltip,
  ResponsiveContainer,
  PieChart,
  Pie,
  Cell,
  Legend,
} from "recharts";

const PIE_COLORS = ["#d6f24b", "#1f6b45", "#10130c", "#5a6052", "#a9af9e", "#e8e8e1", "#eab308", "#ef4444"];

const tooltipStyle = {
  background: "#10130c",
  border: "none",
  borderRadius: "12px",
  color: "#eef0e8",
  fontSize: "13px",
};

interface SimResult {
  campaign_id: string;
  summary: {
    num_creators: number;
    budget_per_creator: number;
    stage_distribution: Record<string, number>;
    reply_type_distribution: Record<string, number>;
    negotiation_outcomes: Record<string, number>;
    meetings_scheduled: number;
    contracts_sent: number;
    contracts_signed: number;
    total_agreed_spend: number;
    avg_agreed_rate: number;
    temporal?: {
      duration_days: number;
      total_events: number;
      active_days: number;
      peak_day: string | null;
    };
  };
  eval_counts: Record<string, number>;
  daily_events_count: number;
}

export default function SimulatorPage() {
  const { mutate: globalMutate } = useSWRConfig();
  const [config, setConfig] = useState({
    campaign_id: "SIM-DASH",
    num_creators: 50,
    budget_per_creator: 5000,
    seed: 42,
    temporal: false,
    duration_days: 60,
  });
  const [running, setRunning] = useState(false);
  const [result, setResult] = useState<SimResult | null>(null);
  const [error, setError] = useState<string | null>(null);

  const [populating, setPopulating] = useState(false);
  const [created, setCreated] = useState<number | null>(null);

  async function handlePopulate() {
    setPopulating(true);
    setCreated(null);
    setError(null);
    try {
      const data = await apiFetch<{ created: number }>("/api/simulator/populate", {
        method: "POST",
        body: JSON.stringify({}),
      });
      setCreated(data.created);
      await globalMutate(
        (key) => typeof key === "string" && key.startsWith("/api/pilot/"),
        undefined,
        { revalidate: true },
      );
    } catch (e) {
      setError(e instanceof Error ? e.message : "Failed to populate team data");
    } finally {
      setPopulating(false);
    }
  }

  async function handleGenerate() {
    setCreated(null);
    setRunning(true);
    setError(null);
    try {
      const res = await apiFetch<SimResult>("/api/simulator/run", {
        method: "POST",
        body: JSON.stringify(config),
      });
      setResult(res);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Simulation failed");
    } finally {
      setRunning(false);
    }
  }

  const stageData = result
    ? Object.entries(result.summary.stage_distribution).map(([name, count]) => ({
        name: name.replace(/_/g, " "),
        count,
      }))
    : [];

  const replyData = result
    ? Object.entries(result.summary.reply_type_distribution).map(
        ([name, count]) => ({ name: name.replace(/_/g, " "), value: count }),
      )
    : [];

  const negotiationData = result
    ? Object.entries(result.summary.negotiation_outcomes).map(
        ([name, count]) => ({ name: name.replace(/_/g, " "), value: count }),
      )
    : [];

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-semibold tracking-tight">Data Simulator</h1>
        <p className="mt-1 text-sm text-muted-foreground">
          Generate synthetic creator data to test the outreach pipeline.
        </p>
      </div>

      <Card className="rounded-2xl">
        <CardHeader>
          <CardTitle className="text-base">Configuration</CardTitle>
        </CardHeader>
        <CardContent className="space-y-4">
          <div className="grid grid-cols-3 gap-4">
            <div>
              <label className="text-sm font-medium text-muted-foreground">Campaign ID</label>
              <Input
                value={config.campaign_id}
                onChange={(e) => setConfig({ ...config, campaign_id: e.target.value })}
              />
            </div>
            <div>
              <label className="text-sm font-medium text-muted-foreground">
                Number of Creators: {config.num_creators}
              </label>
              <Slider
                value={[config.num_creators]}
                onValueChange={(v) => setConfig({ ...config, num_creators: Array.isArray(v) ? v[0] : v })}
                min={5}
                max={200}
                step={5}
                className="mt-2"
              />
            </div>
            <div>
              <label className="text-sm font-medium text-muted-foreground">
                Budget per Creator: ${config.budget_per_creator}
              </label>
              <Slider
                value={[config.budget_per_creator]}
                onValueChange={(v) => setConfig({ ...config, budget_per_creator: Array.isArray(v) ? v[0] : v })}
                min={500}
                max={25000}
                step={500}
                className="mt-2"
              />
            </div>
          </div>
          <div className="grid grid-cols-3 gap-4">
            <div>
              <label className="text-sm font-medium text-muted-foreground">Seed</label>
              <Input
                type="number"
                value={config.seed}
                onChange={(e) => setConfig({ ...config, seed: parseInt(e.target.value) || 0 })}
              />
            </div>
            <div className="flex items-center gap-3">
              <Switch
                checked={config.temporal}
                onCheckedChange={(v) => setConfig({ ...config, temporal: v })}
              />
              <label className="text-sm font-medium">Temporal mode</label>
            </div>
            {config.temporal && (
              <div>
                <label className="text-sm font-medium text-muted-foreground">
                  Duration: {config.duration_days} days
                </label>
                <Slider
                  value={[config.duration_days]}
                  onValueChange={(v) => setConfig({ ...config, duration_days: Array.isArray(v) ? v[0] : v })}
                  min={7}
                  max={180}
                  step={7}
                  className="mt-2"
                />
              </div>
            )}
          </div>

          <button
            onClick={handleGenerate}
            disabled={running || populating}
            className="w-full rounded-full py-3 text-sm font-semibold transition-colors disabled:opacity-50"
            style={{ background: "var(--lime)", color: "var(--on-lime)" }}
          >
            {running ? "Generating..." : "Generate Data"}
          </button>

          <div className="flex flex-wrap items-center gap-3">
            <button
              onClick={handlePopulate}
              disabled={running || populating}
              className="rounded-full border px-5 py-3 text-sm font-semibold disabled:opacity-50"
            >
              {populating ? "Populating..." : "Populate Team Data"}
            </button>
            <p className="text-sm text-muted-foreground">
              Replaces existing TEAM-SIM contacts and their activity.
            </p>
          </div>
          {created !== null && (
            <p role="status" className="text-sm text-forest">
              Created {created} team contacts.
            </p>
          )}
          {error && <p className="text-sm text-red-500">{error}</p>}
        </CardContent>
      </Card>

      {result && (
        <>
          <div className="grid grid-cols-4 gap-4">
            {[
              { label: "Creators", value: result.summary.num_creators },
              { label: "Meetings", value: result.summary.meetings_scheduled },
              { label: "Contracts Signed", value: result.summary.contracts_signed },
              { label: "Total Agreed Spend", value: `$${result.summary.total_agreed_spend.toLocaleString()}` },
            ].map((stat) => (
              <Card key={stat.label} className="rounded-2xl">
                <CardContent className="pt-4 text-center">
                  <div className="text-2xl font-bold">{stat.value}</div>
                  <p className="text-sm text-muted-foreground">{stat.label}</p>
                </CardContent>
              </Card>
            ))}
          </div>

          <div className="grid grid-cols-2 gap-6">
            <Card className="rounded-2xl">
              <CardHeader><CardTitle className="text-base">Stage Distribution</CardTitle></CardHeader>
              <CardContent>
                <ResponsiveContainer width="100%" height={300}>
                  <BarChart data={stageData} layout="vertical">
                    <XAxis type="number" tick={{ fontSize: 12, fill: "#5a6052" }} />
                    <YAxis type="category" dataKey="name" width={160} tick={{ fontSize: 12, fill: "#5a6052" }} />
                    <Tooltip contentStyle={tooltipStyle} />
                    <Bar dataKey="count" fill="#d6f24b" radius={[0, 6, 6, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </CardContent>
            </Card>

            <Card className="rounded-2xl">
              <CardHeader><CardTitle className="text-base">Reply Types</CardTitle></CardHeader>
              <CardContent>
                <ResponsiveContainer width="100%" height={300}>
                  <PieChart>
                    <Pie data={replyData} dataKey="value" nameKey="name" cx="50%" cy="50%" outerRadius={100}>
                      {replyData.map((_, i) => <Cell key={i} fill={PIE_COLORS[i % PIE_COLORS.length]} />)}
                    </Pie>
                    <Tooltip contentStyle={tooltipStyle} />
                    <Legend />
                  </PieChart>
                </ResponsiveContainer>
              </CardContent>
            </Card>

            <Card className="rounded-2xl">
              <CardHeader><CardTitle className="text-base">Negotiation Outcomes</CardTitle></CardHeader>
              <CardContent>
                <ResponsiveContainer width="100%" height={250}>
                  <PieChart>
                    <Pie data={negotiationData} dataKey="value" nameKey="name" cx="50%" cy="50%" outerRadius={80}>
                      {negotiationData.map((_, i) => <Cell key={i} fill={PIE_COLORS[i % PIE_COLORS.length]} />)}
                    </Pie>
                    <Tooltip contentStyle={tooltipStyle} />
                    <Legend />
                  </PieChart>
                </ResponsiveContainer>
              </CardContent>
            </Card>

            <Card className="rounded-2xl">
              <CardHeader><CardTitle className="text-base">Eval Data Generated</CardTitle></CardHeader>
              <CardContent>
                <div className="space-y-2">
                  {Object.entries(result.eval_counts).map(([track, count]) => (
                    <div key={track} className="flex items-center justify-between rounded-xl border px-3 py-2 text-sm">
                      <span className="font-medium">{track.replace(/_/g, " ")}</span>
                      <Badge variant="outline">{count} samples</Badge>
                    </div>
                  ))}
                  {result.daily_events_count > 0 && (
                    <div className="flex items-center justify-between rounded-xl border px-3 py-2 text-sm">
                      <span className="font-medium">daily events</span>
                      <Badge variant="outline">{result.daily_events_count} events</Badge>
                    </div>
                  )}
                </div>
                {result.summary.temporal && (
                  <div className="mt-4 text-sm text-muted-foreground">
                    <p>
                      Duration: {result.summary.temporal.duration_days} days |
                      Active days: {result.summary.temporal.active_days} |
                      Peak: {result.summary.temporal.peak_day || "\u2014"}
                    </p>
                  </div>
                )}
              </CardContent>
            </Card>
          </div>
        </>
      )}
    </div>
  );
}
