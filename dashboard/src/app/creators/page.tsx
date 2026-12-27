"use client";

import { useState } from "react";
import Link from "next/link";
import { useCreators } from "@/lib/hooks/use-creators";
import type { Creator } from "@/lib/types";
import { STAGE_COLORS } from "@/lib/constants";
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

export default function CreatorsPage() {
  const [search, setSearch] = useState("");
  const [stage, setStage] = useState<string>("all");

  const { data, isLoading } = useCreators(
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
      <div>
        <h1 className="text-2xl font-semibold tracking-tight" style={{ color: "#10130c" }}>
          Creators
        </h1>
        <p className="mt-1 text-sm" style={{ color: "#5a6052" }}>
          Search, filter, and manage your creator pipeline.
        </p>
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
                {s.replace(/_/g, " ")}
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
              <Skeleton className="h-4 w-[50px]" />
              <Skeleton className="h-4 w-[90px]" />
              <Skeleton className="h-4 w-[90px]" />
              <Skeleton className="h-4 w-[120px]" />
            </div>
          ))}
        </div>
      ) : filtered.length === 0 ? (
        <p className="text-sm" style={{ color: "#5a6052" }}>
          No creators found. Adjust your filters or run a simulation to generate
          data.
        </p>
      ) : (
        <div style={{ borderRadius: "16px", border: "1px solid #e8e8e1", overflow: "hidden" }}>
          <Table>
            <TableHeader>
              <TableRow style={{ background: "#f5f5f1" }}>
                <TableHead style={{ color: "#5a6052" }}>Name</TableHead>
                <TableHead style={{ color: "#5a6052" }}>Email</TableHead>
                <TableHead style={{ color: "#5a6052" }}>Stage</TableHead>
                <TableHead className="text-right" style={{ color: "#5a6052" }}>Sent Count</TableHead>
                <TableHead style={{ color: "#5a6052" }}>Last Sent</TableHead>
                <TableHead style={{ color: "#5a6052" }}>Next Due</TableHead>
                <TableHead style={{ color: "#5a6052" }}>Next Action</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {filtered.map((creator: Creator) => (
                <TableRow key={creator.id}>
                  <TableCell className="font-medium">
                    <Link
                      href={`/creators/${creator.id}`}
                      className="hover:underline"
                      style={{ color: "#1f6b45" }}
                    >
                      {creator.name}
                    </Link>
                  </TableCell>
                  <TableCell style={{ color: "#5a6052" }}>
                    {creator.email}
                  </TableCell>
                  <TableCell>
                    <Badge
                      variant="secondary"
                      className={STAGE_COLORS[creator.stage] ?? ""}
                    >
                      {creator.stage.replace(/_/g, " ")}
                    </Badge>
                  </TableCell>
                  <TableCell className="text-right" style={{ color: "#10130c" }}>
                    {creator.sent_count}
                  </TableCell>
                  <TableCell style={{ color: "#5a6052" }}>
                    {formatDate(creator.last_sent)}
                  </TableCell>
                  <TableCell style={{ color: "#5a6052" }}>
                    {formatDate(creator.next_due)}
                  </TableCell>
                  <TableCell style={{ color: "#5a6052" }}>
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
