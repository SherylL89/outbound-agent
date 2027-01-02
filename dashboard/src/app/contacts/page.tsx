"use client";

import { useRefreshCrm } from "@/lib/hooks/use-refresh-crm";

import { useState } from "react";
import { LoadError } from "@/components/crm/load-error";
import Link from "next/link";
import { useCreators } from "@/lib/hooks/use-creators";
import { apiFetch } from "@/lib/api";
import type { Creator } from "@/lib/types";
import {
  WORKFLOW_STAGES,
  WORKFLOW_STAGE_COLORS,
  WORKFLOW_STAGE_LABELS,
} from "@/lib/constants";
import { Badge } from "@/components/ui/badge";
import { Input } from "@/components/ui/input";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";
import { Skeleton } from "@/components/ui/skeleton";
import { AddCreatorDialog } from "@/components/crm/add-creator-dialog";
import { ImportCsvDialog } from "@/components/crm/import-csv-dialog";
import { OwnerFilter } from "@/components/crm/owner-filter";

function formatDate(value: string | null): string {
  if (!value) return "\u2014";
  return new Date(value).toLocaleDateString();
}

function StageBadge({ creator }: { creator: Creator }) {
  const stage = creator.workflow_stage ?? creator.stage;
  return (
    <Badge variant="secondary" className={WORKFLOW_STAGE_COLORS[stage] ?? ""}>
      {WORKFLOW_STAGE_LABELS[stage] ?? stage.replace(/_/g, " ")}
    </Badge>
  );
}

function OwnerCell({
  creator,
  owners,
  onAssigned,
}: {
  creator: Creator;
  owners: string[];
  onAssigned: () => void;
}) {
  const [saving, setSaving] = useState(false);
  const [failed, setFailed] = useState(false);

  async function assign(owner: string) {
    setSaving(true);
    setFailed(false);
    try {
      await apiFetch(`/api/pilot/creators/${creator.id}/owner`, {
        method: "PATCH",
        body: JSON.stringify({ owner: owner === "unassigned" ? "" : owner }),
      });
      onAssigned();
    } catch {
      setFailed(true);
    } finally {
      setSaving(false);
    }
  }

  return (
    <>
      <Select
        value={creator.owner ?? "unassigned"}
        onValueChange={(v) => v && assign(v)}
        disabled={saving}
      >
        <SelectTrigger className="w-[130px] data-[size=default]:h-9 text-xs">
          <SelectValue>{creator.owner ?? "Unassigned"}</SelectValue>
        </SelectTrigger>
        <SelectContent>
          <SelectItem value="unassigned">Unassigned</SelectItem>
          {owners.map((o) => (
            <SelectItem key={o} value={o}>
              {o}
            </SelectItem>
          ))}
        </SelectContent>
      </Select>
      {failed && <p role="alert" className="text-xs text-red-600">Failed to assign owner.</p>}
    </>
  );
}

export default function ContactsPage() {
  const [search, setSearch] = useState("");
  const [stage, setStage] = useState<string>("all");
  const [ownerFilter, setOwnerFilter] = useState("all");

  const { data, isLoading, error, mutate } = useCreators(
    stage === "all" ? undefined : stage,
  );

  const { data: allCreators, error: ownersError, mutate: reloadOwners } = useCreators();

  const refreshContacts = useRefreshCrm();

  const creators: Creator[] = data ?? [];

  // Extract unique owners for filter + assignment dropdown
  const owners = [
    ...new Set((allCreators ?? []).map((c) => c.owner).filter(Boolean)),
  ] as string[];

  const filtered = creators.filter((c) => {
    if (ownerFilter !== "all" && c.owner !== ownerFilter) return false;
    if (!search) return true;
    const q = search.toLowerCase();
    return (
      c.name.toLowerCase().includes(q) || c.email.toLowerCase().includes(q)
    );
  });

  return (
    <div className="space-y-8">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="page-title">Contacts</h1>
          <p className="mt-2 text-sm text-muted-foreground">
            Manage your contacts and track their outreach progress.
          </p>
        </div>
        <div className="flex items-center gap-2">
          <ImportCsvDialog onImported={refreshContacts} />
          <AddCreatorDialog onCreated={refreshContacts} />
        </div>
      </div>

      <div className="flex flex-wrap items-center gap-3">
        <Input
          placeholder="Search by name or email..."
          value={search}
          onChange={(e) => setSearch(e.target.value)}
          className="max-w-sm"
        />
        <Select value={stage} onValueChange={(v) => setStage(v ?? "all")}>
          <SelectTrigger className="w-[220px]">
            <SelectValue>
              {stage === "all" ? "All stages" : WORKFLOW_STAGE_LABELS[stage] ?? stage.replace(/_/g, " ")}
            </SelectValue>
          </SelectTrigger>
          <SelectContent>
            <SelectItem value="all">All stages</SelectItem>
            {WORKFLOW_STAGES.map((s) => (
              <SelectItem key={s} value={s}>
                {WORKFLOW_STAGE_LABELS[s] ?? s.replace(/_/g, " ")}
              </SelectItem>
            ))}
          </SelectContent>
        </Select>
        <OwnerFilter
          owners={owners}
          value={ownerFilter}
          onChange={setOwnerFilter}
        />
      </div>

      {stage !== "all" && ownersError && <LoadError resource="owners" retry={reloadOwners} />}
      {error && <LoadError resource="contacts" retry={mutate} />}

      {error && !data ? null : isLoading ? (
        <div className="space-y-3">
          {Array.from({ length: 8 }).map((_, i) => (
            <div key={i} className="flex flex-wrap items-center gap-3">
              <Skeleton className="h-4 w-[140px]" />
              <Skeleton className="h-4 w-[200px]" />
              <Skeleton className="h-5 w-[90px] rounded-full" />
              <Skeleton className="h-4 w-[90px]" />
              <Skeleton className="h-4 w-[120px]" />
            </div>
          ))}
        </div>
      ) : filtered.length === 0 ? (
        <p className="text-sm text-muted-foreground">
          No contacts found. Import a CSV or add contacts to get started.
        </p>
      ) : (
        <div className="rounded-2xl border bg-card shadow-panel overflow-hidden">
          <Table>
            <TableHeader>
              <TableRow className="bg-muted/50">
                <TableHead>Name</TableHead>
                <TableHead>Email</TableHead>
                <TableHead>Stage</TableHead>
                <TableHead>Owner</TableHead>
                <TableHead className="text-right">Emails Sent</TableHead>
                <TableHead>Last Sent</TableHead>
                <TableHead>Next Action</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {filtered.map((creator: Creator) => (
                <TableRow key={creator.id}>
                  <TableCell className="font-medium">
                    <Link
                      href={`/contacts/${creator.id}`}
                      className="text-forest hover:underline"
                    >
                      {creator.name}
                    </Link>
                  </TableCell>
                  <TableCell className="text-muted-foreground">
                    {creator.email}
                  </TableCell>
                  <TableCell>
                    <StageBadge creator={creator} />
                  </TableCell>
                  <TableCell>
                    <OwnerCell
                      creator={creator}
                      owners={owners}
                      onAssigned={refreshContacts}
                    />
                  </TableCell>
                  <TableCell className="text-right">
                    {creator.sent_count}
                  </TableCell>
                  <TableCell className="text-muted-foreground">
                    {formatDate(creator.last_sent)}
                  </TableCell>
                  <TableCell className="text-muted-foreground">
                    {creator.next_action}
                  </TableCell>
                </TableRow>
              ))}
            </TableBody>
          </Table>
        </div>
      )}
    </div>
  );
}
