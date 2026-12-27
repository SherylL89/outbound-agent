"use client";

import { useState } from "react";
import useSWR from "swr";
import { apiFetch, fetcher } from "@/lib/api";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Skeleton } from "@/components/ui/skeleton";
import { LoadError } from "@/components/crm/load-error";
import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  Tooltip,
  ResponsiveContainer,
  Cell,
} from "recharts";

interface EvalTrackResult {
  track: string;
  pass_rate: number;
  threshold: number;
  passed: boolean;
  total: number;
  correct: number;
}

interface EvalReport {
  passed: boolean;
  summary: Record<string, EvalTrackResult>;
}

export default function EvalsPage() {
  const { data: tracks, isLoading, error: tracksError, mutate: mutateTracks } = useSWR<string[]>(
    "/api/evals/tracks",
    fetcher,
  );
  const [running, setRunning] = useState(false);
  const [report, setReport] = useState<EvalReport | null>(null);
  const [error, setError] = useState<string | null>(null);

  async function handleRun() {
    setRunning(true);
    setError(null);
    try {
      const res = await apiFetch<EvalReport>("/api/evals/run", {
        method: "POST",
        body: JSON.stringify({}),
      });
      setReport(res);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Eval run failed");
    } finally {
      setRunning(false);
    }
  }

  const chartData = report
    ? Object.values(report.summary).map((t) => ({
        name: t.track.replace(/_/g, " "),
        pass_rate: Math.round(t.pass_rate * 100),
        threshold: Math.round(t.threshold * 100),
        passed: t.passed,
      }))
    : [];

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-semibold tracking-tight">Evaluations</h1>
          <p className="mt-1 text-sm text-muted-foreground">Run evaluation suites and track quality metrics.</p>
        </div>
        <Button onClick={handleRun} disabled={running}>
          {running ? "Running..." : "Run Evaluations"}
        </Button>
      </div>

      {/* Available tracks */}
      <Card>
        <CardHeader>
          <CardTitle>Available Eval Tracks</CardTitle>
        </CardHeader>
        <CardContent>
          {tracksError ? (
            <LoadError resource="eval tracks" retry={mutateTracks} />
          ) : isLoading ? (
            <Skeleton className="h-8 w-48" />
          ) : !tracks || tracks.length === 0 ? (
            <p className="text-sm text-muted-foreground">
              No eval tracks found. Run the Simulator first to generate eval
              data.
            </p>
          ) : (
            <div className="flex gap-2 flex-wrap">
              {tracks.map((t) => (
                <Badge key={t} variant="outline">
                  {t}
                </Badge>
              ))}
            </div>
          )}
        </CardContent>
      </Card>

      {error && (
        <Card className="border-red-200">
          <CardContent className="pt-6">
            <p className="text-sm text-red-600">{error}</p>
          </CardContent>
        </Card>
      )}

      {report && (
        <>
          {/* Overall result */}
          <Card
            className={
              report.passed ? "border-green-200" : "border-red-200"
            }
          >
            <CardContent className="flex items-center gap-3 pt-6">
              <Badge
                className={
                  report.passed
                    ? "bg-green-100 text-green-800"
                    : "bg-red-100 text-red-800"
                }
              >
                {report.passed ? "PASSED" : "FAILED"}
              </Badge>
              <span className="text-sm text-muted-foreground">
                {Object.values(report.summary).filter((t) => t.passed).length}/
                {Object.values(report.summary).length} tracks passing
              </span>
            </CardContent>
          </Card>

          {/* Pass rate chart */}
          <Card>
            <CardHeader>
              <CardTitle>Pass Rates</CardTitle>
            </CardHeader>
            <CardContent>
              <ResponsiveContainer width="100%" height={300}>
                <BarChart data={chartData} layout="vertical">
                  <XAxis type="number" domain={[0, 100]} unit="%" />
                  <YAxis
                    type="category"
                    dataKey="name"
                    width={180}
                    fontSize={12}
                  />
                  <Tooltip formatter={(v) => `${v}%`} contentStyle={{ background: "#10130c", border: "none", borderRadius: "8px", color: "#eef0e8", fontSize: "13px" }} />
                  <Bar dataKey="pass_rate" radius={[0, 4, 4, 0]}>
                    {chartData.map((entry, i) => (
                      <Cell
                        key={i}
                        fill={entry.passed ? "#1f6b45" : "#ef4444"}
                      />
                    ))}
                  </Bar>
                </BarChart>
              </ResponsiveContainer>
            </CardContent>
          </Card>

          {/* Detail table */}
          <Card>
            <CardHeader>
              <CardTitle>Track Details</CardTitle>
            </CardHeader>
            <CardContent>
              <table className="w-full text-sm">
                <thead>
                  <tr className="border-b text-left text-muted-foreground">
                    <th className="pb-2 font-medium">Track</th>
                    <th className="pb-2 font-medium">Status</th>
                    <th className="pb-2 font-medium text-right">Correct</th>
                    <th className="pb-2 font-medium text-right">Total</th>
                    <th className="pb-2 font-medium text-right">Pass Rate</th>
                    <th className="pb-2 font-medium text-right">Threshold</th>
                  </tr>
                </thead>
                <tbody>
                  {Object.values(report.summary).map((t) => (
                    <tr key={t.track} className="border-b last:border-0">
                      <td className="py-2 font-medium">
                        {t.track.replace(/_/g, " ")}
                      </td>
                      <td className="py-2">
                        <Badge
                          className={
                            t.passed
                              ? "bg-green-100 text-green-800"
                              : "bg-red-100 text-red-800"
                          }
                        >
                          {t.passed ? "Pass" : "Fail"}
                        </Badge>
                      </td>
                      <td className="py-2 text-right">{t.correct}</td>
                      <td className="py-2 text-right">{t.total}</td>
                      <td className="py-2 text-right">
                        {(t.pass_rate * 100).toFixed(1)}%
                      </td>
                      <td className="py-2 text-right">
                        {(t.threshold * 100).toFixed(0)}%
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </CardContent>
          </Card>
        </>
      )}
    </div>
  );
}
