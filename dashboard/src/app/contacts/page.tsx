"use client";

import { useState } from "react";
import Link from "next/link";
import { useCreators } from "@/lib/hooks/use-creators";
import type { Creator } from "@/lib/types";
import { CRM_STAGE_COLORS, CRM_STAGE_LABELS } from "@/lib/constants";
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

const STAGES = [
  "outreach",
  "reply_received",
  "review_needed",
  "closed",
  "sequence_complete_no_reply",
  "paused_ooo",
] as const;

function formatDate(value: string | null): string {
  if (!value) return "\u2014";
  return new Date(value).toLocaleDateString();
}

export default function ContactsPage() {
  const [search, setSearch] = useState("");
  const [stage, setStage] = useState<string>("all");

  const { data, isLoading, mutate } = useCreators(
    stage === "all" ? undefined : stage,
  );

  const filtered = (data ?? []).filter((c: Creator) => {
    if (!search) return true;
    const q = search.toLowerCase();
    return (
      c.name.toLowerCase().includes(q) || c.email.toLowerCase().includes(q)
    );
  });

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-semibold tracking-tight">Contacts</h1>
          <p className="mt-1 text-sm text-muted-foreground">
            Manage your creator contacts and track their progress.
          </p>
        </div>
        <AddCreatorDialog onCreated={() => mutate()} />
      </div>

      <div className="flex items-center gap-4">
        <Input
          placeholder="Search by name or email..."
          value={search}
          onChange={(e) => setSearch(e.target.value)}
          className="max-w-sm"
        />
        <Select value={stage} onValueChange={(v) => setStage(v ?? "all")}>
          <SelectTrigger className="w-[220px]">
            <SelectValue placeholder="Filter by stage" />
          </SelectTrigger>
          <SelectContent>
            <SelectItem value="all">All stages</SelectItem>
            {STAGES.map((s) => (
              <SelectItem key={s} value={s}>
                {CRM_STAGE_LABELS[s] ?? s.replace(/_/g, " ")}
              </SelectItem>
            ))}
          </SelectContent>
        </Select>
      </div>

      {isLoading ? (
        <div className="space-y-3">
          {Array.from({ length: 8 }).map((_, i) => (
            <div key={i} className="flex items-center gap-4">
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
          No contacts found. Add creators or run a simulation to generate data.
        </p>
      ) : (
        <div className="rounded-2xl border overflow-hidden">
          <Table>
            <TableHeader>
              <TableRow className="bg-muted/50">
                <TableHead>Name</TableHead>
                <TableHead>Email</TableHead>
                <TableHead>Stage</TableHead>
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
                    <Badge
                      variant="secondary"
                      className={CRM_STAGE_COLORS[creator.stage] ?? ""}
                    >
                      {CRM_STAGE_LABELS[creator.stage] ??
                        creator.stage.replace(/_/g, " ")}
                    </Badge>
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
