import { computeStage } from "@/lib/workflow-stage";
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

export function usePipeline() {
  const { data: creators, isLoading: creatorsLoading, error: creatorsError, mutate: mutateCreators } = useSWR<Creator[]>(
    "/api/pilot/creators",
    fetcher,
    { refreshInterval: 10000 },
  );
  // Enriched responses need no extra queries. Resolve legacy rows together so
  // a closed contact cannot flash as lost while its contracts are loading.
  const missing = creators?.filter((c) => !c.workflow_stage).map((c) => c.id) ?? [];
  const fallback = useSWR(
    missing.length ? ["/api/contracts/creator", missing] as const : null,
    async ([base, ids]) => {
      const [negotiations, meetings, contracts] = await Promise.all([
        fetcher<Negotiation[]>("/api/negotiations"),
        fetcher<Meeting[]>("/api/meetings/pending"),
        Promise.all(ids.map((id) => fetcher<Contract[]>(`${base}/${encodeURIComponent(id)}`))),
      ]);
      return new Map(ids.map((id, index) => [id, {
        // Negotiations are returned newest first.
        negotiation: negotiations.find((n) => n.creator === id) ?? null,
        meetings: meetings.filter((m) => m.creator === id),
        contracts: contracts[index],
      }]));
    },
    { refreshInterval: 10000 },
  );

  const isLoading = creatorsLoading || fallback.isLoading;
  const error = creatorsError || fallback.error;

  function mutate() {
    void mutateCreators();
    if (missing.length) void fallback.mutate();
  }

  // Build pipeline cards
  const cards: PipelineCard[] = [];
  if (creators) {
    for (const c of creators) {
      const details = fallback.data?.get(c.id);
      if (!c.workflow_stage && !details) continue;
      const stage = c.workflow_stage ?? computeStage(
        c, details?.negotiation ?? null, details?.meetings, details?.contracts,
      );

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
