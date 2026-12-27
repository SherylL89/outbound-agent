import useSWR from "swr";
import { fetcher } from "@/lib/api";
import type { Creator, Negotiation, Meeting, Contract } from "@/lib/types";
import type { WorkflowStage } from "@/lib/constants";

export interface PipelineCard {
  id: string;
  name: string;
  email: string;
  stage: WorkflowStage;
  nextAction: string;
  nextDue: string | null;
  pendingActions: number;
  batch: string;
  owner: string | null;
}

export interface FunnelMetrics {
  total: number;
  responseRate: number; // percentage
  activeDeals: number;
  pendingApprovals: number;
  overdueCount: number;
}

export interface TeamLeaderRow {
  owner: string;
  total: number;
  activeDeals: number;
  closedWon: number;
}

/** Compute workflow stage from creator data + negotiation + meetings + contracts */
export function computeStage(
  creator: Creator,
  negotiation: Negotiation | null,
  meetings?: Meeting[],
  contracts?: Contract[],
): WorkflowStage {
  // Signed/verified contract → closed_won
  if (contracts?.some((c) => c.status === "signed" || c.status === "verified")) {
    return "closed_won";
  }

  if (creator.stage === "closed") return "closed_lost";

  // Active negotiation → check if contracting or negotiating
  if (negotiation && negotiation.status !== "closed") {
    if (negotiation.status === "agreed") return "contracting";
    // Check for active meeting during negotiation
    const activeMeeting = meetings?.find(
      (m) => m.status === "proposed" || m.status === "confirmed",
    );
    if (activeMeeting) return "meeting";
    return "negotiating";
  }

  // Active meeting (no negotiation or negotiation closed)
  const activeMeeting = meetings?.find(
    (m) => m.status === "proposed" || m.status === "confirmed",
  );
  if (activeMeeting) return "meeting";

  // Map backend stage to workflow stage
  if (creator.stage === "review_needed") return "replied";
  if (creator.stage === "reply_received") return "replied";

  // Sourced vs outreach_sent
  if (creator.sent_count === 0) return "sourced";
  if (creator.last_inbound) return "replied";

  return "outreach_sent";
}

export function usePipeline() {
  const { data: creators, isLoading: creatorsLoading, error: creatorsError, mutate: mutateCreators } = useSWR<Creator[]>(
    "/api/pilot/creators",
    fetcher,
    { refreshInterval: 10000 },
  );
  const { data: negotiations, isLoading: negsLoading, error: negotiationsError, mutate: mutateNegotiations } = useSWR<Negotiation[]>(
    "/api/negotiations",
    fetcher,
    { refreshInterval: 10000 },
  );
  const { data: pendingMeetings, error: meetingsError, mutate: mutateMeetings } = useSWR<Meeting[]>(
    "/api/meetings/pending",
    fetcher,
    { refreshInterval: 10000 },
  );

  const isLoading = creatorsLoading || negsLoading;
  const error = creatorsError || negotiationsError || meetingsError;

  function mutate() {
    mutateCreators();
    mutateNegotiations();
    mutateMeetings();
  }

  // Build lookup maps
  const negMap = new Map<string, Negotiation>();
  if (negotiations) {
    for (const n of negotiations) {
      negMap.set(n.creator, n);
    }
  }

  const meetingsMap = new Map<string, Meeting[]>();
  if (pendingMeetings) {
    for (const m of pendingMeetings) {
      const list = meetingsMap.get(m.creator) ?? [];
      list.push(m);
      meetingsMap.set(m.creator, list);
    }
  }

  // Build pipeline cards
  const cards: PipelineCard[] = [];
  if (creators) {
    for (const c of creators) {
      const neg = negMap.get(c.id) ?? null;
      const meetings = meetingsMap.get(c.id) ?? [];
      const stage = c.workflow_stage ?? computeStage(c, neg, meetings);

      cards.push({
        id: c.id,
        name: c.name,
        email: c.email,
        stage,
        nextAction: c.next_action,
        nextDue: c.next_due,
        pendingActions: 0,
        batch: c.batch,
        owner: c.owner,
      });
    }
  }

  // Compute overdue count (cards where nextDue is in the past)
  const now = new Date();
  const overdueCount = cards.filter(
    (c) => c.nextDue && new Date(c.nextDue) < now,
  ).length;

  // Compute funnel metrics
  const outreachSent = cards.filter((c) => c.stage !== "sourced").length;
  const replied = cards.filter((c) =>
    ["replied", "negotiating", "meeting", "contracting", "closed_won"].includes(c.stage),
  ).length;
  const activeDeals = cards.filter((c) =>
    ["negotiating", "meeting", "contracting"].includes(c.stage),
  ).length;

  const metrics: FunnelMetrics = {
    total: cards.length,
    responseRate: outreachSent > 0 ? Math.round((replied / outreachSent) * 100) : 0,
    activeDeals,
    pendingApprovals: 0, // filled from summary on the page
    overdueCount,
  };

  // Team leaderboard
  const teamMap = new Map<string, TeamLeaderRow>();
  for (const card of cards) {
    if (!card.owner) continue;
    const row = teamMap.get(card.owner) ?? {
      owner: card.owner,
      total: 0,
      activeDeals: 0,
      closedWon: 0,
    };
    row.total++;
    if (["negotiating", "meeting", "contracting"].includes(card.stage)) row.activeDeals++;
    if (card.stage === "closed_won") row.closedWon++;
    teamMap.set(card.owner, row);
  }
  const teamLeaderboard = [...teamMap.values()].sort(
    (a, b) => b.closedWon - a.closedWon || b.activeDeals - a.activeDeals,
  );

  // Extract unique owners for filter
  const owners = [...new Set(cards.map((c) => c.owner).filter(Boolean))] as string[];

  return { cards, metrics, owners, isLoading, teamLeaderboard, error, mutate };
}
