import { useMemo } from "react";
import type { Action, Negotiation, NegotiationRound, Meeting, Contract, Milestone } from "@/lib/types";

export type TimelineEntryKind = "email" | "negotiation" | "meeting" | "contract" | "milestone";

export interface TimelineEntry {
  id: string;
  kind: TimelineEntryKind;
  title: string;
  description: string;
  status: string;
  date: string;
  data: Action | NegotiationRound | Meeting | Contract | Milestone;
}

export function useCreatorTimeline({
  actions,
  negotiation,
  meetings,
  contracts,
  milestones,
}: {
  actions: Action[];
  negotiation: Negotiation | null;
  meetings: Meeting[];
  contracts: Contract[];
  milestones: Milestone[];
}): TimelineEntry[] {
  return useMemo(() => {
    const entries: TimelineEntry[] = [];

    // Actions (emails)
    for (const a of actions) {
      entries.push({
        id: `action-${a.id}`,
        kind: "email",
        title: `${a.kind.replace(/_/g, " ")}`,
        description: truncate(a.payload, 120),
        status: a.status,
        date: a.created_at,
        data: a,
      });
    }

    // Negotiation rounds
    if (negotiation?.rounds) {
      for (const r of negotiation.rounds) {
        entries.push({
          id: `round-${r.id}`,
          kind: "negotiation",
          title: `Round ${r.seq} — ${r.amount} ${r.currency}`,
          description: r.notes ?? `${r.actor} ${r.state}`,
          status: r.state,
          date: r.created_at,
          data: r,
        });
      }
    }

    // Meetings
    for (const m of meetings) {
      entries.push({
        id: `meeting-${m.id}`,
        kind: "meeting",
        title: `Meeting — ${m.status}`,
        description: m.outcome ?? `Proposed ${new Date(m.proposed_at).toLocaleDateString()}`,
        status: m.status,
        date: m.proposed_at,
        data: m,
      });
    }

    // Contracts
    for (const c of contracts) {
      entries.push({
        id: `contract-${c.id}`,
        kind: "contract",
        title: `${c.kind.toUpperCase()} — ${c.status}`,
        description: c.kind === "nda" ? "Non-disclosure agreement" : (c.amount != null ? `${c.amount} ${c.currency}` : "No amount set"),
        status: c.status,
        date: c.created_at,
        data: c,
      });
    }

    // Milestones
    for (const m of milestones) {
      entries.push({
        id: `milestone-${m.creator}-${m.name}`,
        kind: "milestone",
        title: `${m.scope}: ${m.name}`,
        description: m.evidence || "",
        status: m.status,
        date: "", // milestones don't have a date
        data: m,
      });
    }

    // Sort by date descending (newest first), undated at end
    entries.sort((a, b) => {
      if (!a.date && !b.date) return 0;
      if (!a.date) return 1;
      if (!b.date) return -1;
      return new Date(b.date).getTime() - new Date(a.date).getTime();
    });

    return entries;
  }, [actions, negotiation, meetings, contracts, milestones]);
}

function truncate(str: string, len: number): string {
  try {
    const parsed = JSON.parse(str);
    if (parsed.subject) return parsed.subject;
    if (parsed.body) return parsed.body.slice(0, len);
  } catch { /* not JSON */ }
  return str.length > len ? str.slice(0, len) + "\u2026" : str;
}
