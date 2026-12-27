"use client";

import { useState } from "react";
import { useTemplateClients, useTemplates } from "@/lib/hooks/use-templates";
import { apiFetch } from "@/lib/api";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { Skeleton } from "@/components/ui/skeleton";
import type { Template } from "@/lib/types";
import { LoadError } from "@/components/crm/load-error";

export default function TemplatesPage() {
  const { data: clients, isLoading: loadingClients, error: clientsError, mutate: mutateClients } = useTemplateClients();
  const [selectedClient, setSelectedClient] = useState("default");
  const { data: templates, isLoading: loadingTemplates, error: templatesError, mutate: mutateTemplates } =
    useTemplates(selectedClient);
  const [selectedTemplate, setSelectedTemplate] = useState<Template | null>(
    null,
  );
  const [variables, setVariables] = useState<Record<string, string>>({});
  const [rendered, setRendered] = useState<{
    subject: string;
    body: string;
  } | null>(null);
  const [rendering, setRendering] = useState(false);

  function selectTemplate(t: Template) {
    setSelectedTemplate(t);
    setRendered(null);
    const vars: Record<string, string> = {};
    for (const v of [...t.required, ...t.optional]) {
      vars[v] = "";
    }
    setVariables(vars);
  }

  async function handleRender() {
    if (!selectedTemplate) return;
    setRendering(true);
    try {
      const res = await apiFetch<{ subject: string; body: string }>(
        "/api/templates/render",
        {
          method: "POST",
          body: JSON.stringify({
            client: selectedClient,
            kind: selectedTemplate.kind,
            variables,
          }),
        },
      );
      setRendered(res);
    } catch {
      // ignore
    } finally {
      setRendering(false);
    }
  }

  if (clientsError) {
    return (
      <div className="space-y-6">
        <div>
          <h1 className="text-2xl font-semibold tracking-tight">Templates</h1>
          <p className="mt-1 text-sm text-muted-foreground">Browse and preview email templates for outreach sequences.</p>
        </div>
        <LoadError resource="clients" retry={mutateClients} />
      </div>
    );
  }

  if (loadingClients) {
    return (
      <div className="space-y-6">
        <div>
          <h1 className="text-2xl font-semibold tracking-tight">Templates</h1>
          <p className="mt-1 text-sm text-muted-foreground">Browse and preview email templates for outreach sequences.</p>
        </div>
        <Skeleton className="h-64 w-full" />
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-semibold tracking-tight">Templates</h1>
          <p className="mt-1 text-sm text-muted-foreground">Browse and preview email templates for outreach sequences.</p>
        </div>
        <Select value={selectedClient} onValueChange={(v) => setSelectedClient(v ?? "default")}>
          <SelectTrigger className="w-48">
            <SelectValue placeholder="Client" />
          </SelectTrigger>
          <SelectContent>
            {(clients || []).map((c) => (
              <SelectItem key={c} value={c}>
                {c}
              </SelectItem>
            ))}
          </SelectContent>
        </Select>
      </div>

      <div className="grid grid-cols-3 gap-6">
        {/* Template list */}
        <div className="space-y-2">
          {templatesError ? (
            <LoadError resource="templates" retry={mutateTemplates} />
          ) : loadingTemplates ? (
            [1, 2, 3].map((i) => (
              <Skeleton key={i} className="h-12 w-full" />
            ))
          ) : (templates || []).length === 0 ? (
            <p className="text-sm text-muted-foreground">
              No templates for this client
            </p>
          ) : (
            (templates || []).map((t) => (
              <Card
                key={t.id}
                className={`cursor-pointer transition-colors hover:border-primary/50 ${
                  selectedTemplate?.id === t.id ? "border-primary" : ""
                }`}
                onClick={() => selectTemplate(t)}
              >
                <CardContent className="flex items-center justify-between py-3">
                  <span className="font-medium text-sm">{t.name}</span>
                  <Badge variant="outline">{t.kind}</Badge>
                </CardContent>
              </Card>
            ))
          )}
        </div>

        {/* Template detail + render */}
        <div className="col-span-2 space-y-4">
          {selectedTemplate ? (
            <>
              <Card>
                <CardHeader>
                  <CardTitle className="text-lg">
                    {selectedTemplate.name}
                  </CardTitle>
                </CardHeader>
                <CardContent className="space-y-4">
                  <div>
                    <p className="text-sm text-muted-foreground mb-1">
                      Subject
                    </p>
                    <code className="text-sm bg-muted px-2 py-1 rounded block">
                      {selectedTemplate.subject}
                    </code>
                  </div>
                  <div>
                    <p className="text-sm text-muted-foreground mb-1">Body</p>
                    <pre className="text-sm bg-muted p-3 rounded whitespace-pre-wrap">
                      {selectedTemplate.body}
                    </pre>
                  </div>
                  <div className="flex gap-2 flex-wrap">
                    <span className="text-sm text-muted-foreground">
                      Required:
                    </span>
                    {selectedTemplate.required.map((v) => (
                      <Badge key={v} variant="default">
                        {v}
                      </Badge>
                    ))}
                    {selectedTemplate.optional.length > 0 && (
                      <>
                        <span className="text-sm text-muted-foreground ml-2">
                          Optional:
                        </span>
                        {selectedTemplate.optional.map((v) => (
                          <Badge key={v} variant="outline">
                            {v}
                          </Badge>
                        ))}
                      </>
                    )}
                  </div>
                </CardContent>
              </Card>

              <Card>
                <CardHeader>
                  <CardTitle className="text-lg">Preview</CardTitle>
                </CardHeader>
                <CardContent className="space-y-3">
                  {Object.keys(variables).map((key) => (
                    <div key={key}>
                      <label className="text-sm font-medium">{key}</label>
                      <Input
                        value={variables[key]}
                        onChange={(e) =>
                          setVariables({ ...variables, [key]: e.target.value })
                        }
                        placeholder={key}
                      />
                    </div>
                  ))}
                  <Button onClick={handleRender} disabled={rendering}>
                    {rendering ? "Rendering..." : "Render Preview"}
                  </Button>
                  {rendered && (
                    <div className="mt-4 space-y-2">
                      <div>
                        <p className="text-sm font-medium">Subject</p>
                        <p className="text-sm bg-muted px-2 py-1 rounded">
                          {rendered.subject}
                        </p>
                      </div>
                      <div>
                        <p className="text-sm font-medium">Body</p>
                        <pre className="text-sm bg-muted p-3 rounded whitespace-pre-wrap">
                          {rendered.body}
                        </pre>
                      </div>
                    </div>
                  )}
                </CardContent>
              </Card>
            </>
          ) : (
            <Card>
              <CardContent className="pt-6">
                <p className="text-sm text-muted-foreground">
                  Select a template to view details and preview
                </p>
              </CardContent>
            </Card>
          )}
        </div>
      </div>
    </div>
  );
}
