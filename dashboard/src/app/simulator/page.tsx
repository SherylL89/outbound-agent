"use client";

import { useState } from "react";
import { apiFetch } from "@/lib/api";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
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

  async function handleGenerate() {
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
        <p className="mt-1 text-sm text-muted-foreground">Generate synthetic creator data to test the outreach pipeline.</p>
      </div>

      <Card>
        <CardHeader>
          <CardTitle>Configuration</CardTitle>
        </CardHeader>
        <CardContent className="space-y-4">
          <div className="grid grid-cols-3 gap-4">
            <div>
              <label className="text-sm font-medium">Campaign ID</label>
              <Input
                value={config.campaign_id}
                onChange={(e) =>
                  setConfig({ ...config, campaign_id: e.target.value })
                }
              />
            </div>
            <div>
              <label className="text-sm font-medium">
                Number of Creators: {config.num_creators}
              </label>
              <Slider
                value={[config.num_creators]}
                onValueChange={(v) =>
                  setConfig({ ...config, num_creators: Array.isArray(v) ? v[0] : v })
                }
                min={5}
                max={200}
                step={5}
                className="mt-2"
              />
            </div>
            <div>
              <label className="text-sm font-medium">
                Budget per Creator: ${config.budget_per_creator}
              </label>
              <Slider
                value={[config.budget_per_creator]}
                onValueChange={(v) =>
                  setConfig({ ...config, budget_per_creator: Array.isArray(v) ? v[0] : v })
                }
                min={500}
                max={25000}
                step={500}
                className="mt-2"
              />
            </div>
          </div>
          <div className="grid grid-cols-3 gap-4">
            <div>
              <label className="text-sm font-medium">Seed</label>
              <Input
                type="number"
                value={config.seed}
                onChange={(e) =>
                  setConfig({ ...config, seed: parseInt(e.target.value) || 0 })
                }
              />
            </div>
            <div className="flex items-center gap-3">
              <Switch
                checked={config.temporal}
                onCheckedChange={(v) =>
                  setConfig({ ...config, temporal: v })
                }
              />
              <label className="text-sm font-medium">Temporal mode</label>
            </div>
            {config.temporal && (
              <div>
                <label className="text-sm font-medium">
                  Duration: {config.duration_days} days
                </label>
                <Slider
                  value={[config.duration_days]}
                  onValueChange={(v) =>
                    setConfig({ ...config, duration_days: Array.isArray(v) ? v[0] : v })
                  }
                  min={7}
                  max={180}
                  step={7}
                  className="mt-2"
                />
              </div>
            )}
          </div>

          <Button
            onClick={handleGenerate}
            disabled={running}
            size="lg"
            className="w-full font-semibold" style={{ background: "#d6f24b", color: "#10130c" }}
          >
            {running ? "Generating..." : "Generate Data"}
          </Button>

          {error && (
            <p className="text-sm text-red-500">{error}</p>
          )}
        </CardContent>
      </Card>

      {result && (
        <>
          {/* Summary stats */}
          <div className="grid grid-cols-4 gap-4">
            <Card>
              <CardContent className="pt-4 text-center">
                <div className="text-2xl font-bold">
                  {result.summary.num_creators}
                </div>
                <p className="text-sm text-muted-foreground">Creators</p>
              </CardContent>
            </Card>
            <Card>
              <CardContent className="pt-4 text-center">
                <div className="text-2xl font-bold">
                  {result.summary.meetings_scheduled}
                </div>
                <p className="text-sm text-muted-foreground">Meetings</p>
              </CardContent>
            </Card>
            <Card>
              <CardContent className="pt-4 text-center">
                <div className="text-2xl font-bold">
                  {result.summary.contracts_signed}
                </div>
                <p className="text-sm text-muted-foreground">
                  Contracts Signed
                </p>
              </CardContent>
            </Card>
            <Card>
              <CardContent className="pt-4 text-center">
                <div className="text-2xl font-bold">
                  ${result.summary.total_agreed_spend.toLocaleString()}
                </div>
                <p className="text-sm text-muted-foreground">
                  Total Agreed Spend
                </p>
              </CardContent>
            </Card>
          </div>

          {/* Charts */}
          <div className="grid grid-cols-2 gap-6">
            <Card>
              <CardHeader>
                <CardTitle>Stage Distribution</CardTitle>
              </CardHeader>
              <CardContent>
                <ResponsiveContainer width="100%" height={300}>
                  <BarChart data={stageData} layout="vertical">
                    <XAxis type="number" />
                    <YAxis
                      type="category"
                      dataKey="name"
                      width={160}
                      fontSize={12}
                    />
                    <Tooltip contentStyle={{ background: "#10130c", border: "none", borderRadius: "8px", color: "#eef0e8", fontSize: "13px" }} />
                    <Bar dataKey="count" fill="#d6f24b" radius={[0, 4, 4, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </CardContent>
            </Card>

            <Card>
              <CardHeader>
                <CardTitle>Reply Types</CardTitle>
              </CardHeader>
              <CardContent>
                <ResponsiveContainer width="100%" height={300}>
                  <PieChart>
                    <Pie
                      data={replyData}
                      dataKey="value"
                      nameKey="name"
                      cx="50%"
                      cy="50%"
                      outerRadius={100}
                    >
                      {replyData.map((_, i) => (
                        <Cell
                          key={i}
                          fill={PIE_COLORS[i % PIE_COLORS.length]}
                        />
                      ))}
                    </Pie>
                    <Tooltip contentStyle={{ background: "#10130c", border: "none", borderRadius: "8px", color: "#eef0e8", fontSize: "13px" }} />
                    <Legend />
                  </PieChart>
                </ResponsiveContainer>
              </CardContent>
            </Card>

            <Card>
              <CardHeader>
                <CardTitle>Negotiation Outcomes</CardTitle>
              </CardHeader>
              <CardContent>
                <ResponsiveContainer width="100%" height={250}>
                  <PieChart>
                    <Pie
                      data={negotiationData}
                      dataKey="value"
                      nameKey="name"
                      cx="50%"
                      cy="50%"
                      outerRadius={80}
                    >
                      {negotiationData.map((_, i) => (
                        <Cell
                          key={i}
                          fill={PIE_COLORS[i % PIE_COLORS.length]}
                        />
                      ))}
                    </Pie>
                    <Tooltip contentStyle={{ background: "#10130c", border: "none", borderRadius: "8px", color: "#eef0e8", fontSize: "13px" }} />
                    <Legend />
                  </PieChart>
                </ResponsiveContainer>
              </CardContent>
            </Card>

            <Card>
              <CardHeader>
                <CardTitle>Eval Data Generated</CardTitle>
              </CardHeader>
              <CardContent>
                <div className="space-y-2">
                  {Object.entries(result.eval_counts).map(([track, count]) => (
                    <div
                      key={track}
                      className="flex items-center justify-between rounded-md border px-3 py-2 text-sm"
                    >
                      <span className="font-medium">
                        {track.replace(/_/g, " ")}
                      </span>
                      <Badge variant="outline">{count} samples</Badge>
                    </div>
                  ))}
                  {result.daily_events_count > 0 && (
                    <div className="flex items-center justify-between rounded-md border px-3 py-2 text-sm">
                      <span className="font-medium">daily events</span>
                      <Badge variant="outline">
                        {result.daily_events_count} events
                      </Badge>
                    </div>
                  )}
                </div>
                {result.summary.temporal && (
                  <div className="mt-4 text-sm text-muted-foreground">
                    <p>
                      Duration: {result.summary.temporal.duration_days} days |
                      Active days: {result.summary.temporal.active_days} |
                      Peak: {result.summary.temporal.peak_day || "—"}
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
