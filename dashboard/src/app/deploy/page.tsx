"use client";

import { useState } from "react";
import { apiFetch } from "@/lib/api";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { CheckCircle2, XCircle, AlertTriangle } from "lucide-react";

interface ValidateResult {
  valid: boolean;
  errors: string[];
  config_path: string;
}

export default function DeployPage() {
  const [configPath, setConfigPath] = useState("");
  const [validating, setValidating] = useState(false);
  const [result, setResult] = useState<ValidateResult | null>(null);
  const [error, setError] = useState<string | null>(null);

  async function handleValidate() {
    setValidating(true);
    setError(null);
    try {
      const res = await apiFetch<ValidateResult>("/api/deploy/validate", {
        method: "POST",
        body: JSON.stringify({ config_path: configPath }),
      });
      setResult(res);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Validation failed");
    } finally {
      setValidating(false);
    }
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-semibold tracking-tight">Deploy</h1>
        <p className="mt-1 text-sm text-muted-foreground">Configuration status and deployment information.</p>
      </div>

      {/* Config validator */}
      <Card>
        <CardHeader>
          <CardTitle>Config Validator</CardTitle>
        </CardHeader>
        <CardContent className="space-y-4">
          <div>
            <label className="text-sm font-medium">
              Config Path (leave blank for default)
            </label>
            <Input
              value={configPath}
              onChange={(e) => setConfigPath(e.target.value)}
              placeholder="/path/to/config.json"
            />
          </div>
          <Button onClick={handleValidate} disabled={validating}>
            {validating ? "Validating..." : "Validate Config"}
          </Button>

          {error && (
            <div className="flex items-center gap-2 text-sm text-red-600">
              <XCircle className="h-4 w-4" />
              {error}
            </div>
          )}

          {result && (
            <div className="space-y-3">
              <div className="flex items-center gap-2">
                {result.valid ? (
                  <>
                    <CheckCircle2 className="h-5 w-5 text-green-500" />
                    <span className="font-medium text-green-700">
                      Configuration is valid
                    </span>
                  </>
                ) : (
                  <>
                    <XCircle className="h-5 w-5 text-red-500" />
                    <span className="font-medium text-red-700">
                      Configuration has errors
                    </span>
                  </>
                )}
              </div>
              <p className="text-sm text-muted-foreground">
                Path: {result.config_path}
              </p>
              {result.errors.length > 0 && (
                <div className="space-y-1">
                  {result.errors.map((err, i) => (
                    <div
                      key={i}
                      className="flex items-start gap-2 rounded-md border border-red-200 bg-red-50 px-3 py-2 text-sm text-red-700 dark:bg-red-950 dark:border-red-800 dark:text-red-300"
                    >
                      <AlertTriangle className="h-4 w-4 mt-0.5 shrink-0" />
                      {err}
                    </div>
                  ))}
                </div>
              )}
            </div>
          )}
        </CardContent>
      </Card>

      {/* CI/CD info */}
      <Card>
        <CardHeader>
          <CardTitle>CI Pipeline</CardTitle>
        </CardHeader>
        <CardContent className="space-y-3">
          <p className="text-sm text-muted-foreground">
            The CI pipeline runs automatically on push and includes:
          </p>
          <div className="space-y-2">
            {[
              { step: "Unit Tests", desc: "181 tests across all modules" },
              {
                step: "Simulation",
                desc: "Generate 30 creators with temporal mode",
              },
              {
                step: "Eval Runner",
                desc: "Classification (80%) and extraction (70%) thresholds",
              },
              { step: "Config Validation", desc: "Validate reference config" },
              { step: "Demo Script", desc: "End-to-end demo run" },
            ].map(({ step, desc }) => (
              <div
                key={step}
                className="flex items-center justify-between rounded-md border px-3 py-2"
              >
                <div>
                  <span className="text-sm font-medium">{step}</span>
                  <span className="ml-2 text-sm text-muted-foreground">
                    {desc}
                  </span>
                </div>
                <Badge variant="outline">automated</Badge>
              </div>
            ))}
          </div>
        </CardContent>
      </Card>
    </div>
  );
}
