import useSWR from "swr";
import { fetcher } from "@/lib/api";
import type { Creator, Negotiation } from "@/lib/types";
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
}

/** Compute workflow stage from creator data + negotiation status */
function computeStage(
  creator: Creator,
  negotiation: Negotiation | null,
): WorkflowStage {
  // Closed states
  if (creator.stage === "closed") {
    return "closed_lost";
  }

  // Active negotiation → check if contracting or negotiating
  if (negotiation) {
    if (negotiation.status === "agreed") return "contracting";
    if (!["closed"].includes(negotiation.status)) return "negotiating";
  }

  // Map backend stage to workflow stage
  if (creator.stage === "review_needed") return "replied";
  if (creator.stage === "reply_received") return "replied";

  // Sourced vs outreach_sent
  if (creator.sent_count === 0) return "sourced";
  if (creator.last_inbound) return "replied";

  return "outreach_sent";
}

export function usePipeline() {
  const { data: creators, isLoading: creatorsLoading } = useSWR<Creator[]>(
    "/api/pilot/creators",
    fetcher,
    { refreshInterval: 10000 },
  );
  const { data: negotiations, isLoading: negsLoading } = useSWR<Negotiation[]>(
    "/api/negotiations",
    fetcher,
    { refreshInterval: 10000 },
  );

  const isLoading = creatorsLoading || negsLoading;

  // Build pipeline cards
  const cards: PipelineCard[] = [];
  if (creators) {
    const negMap = new Map<string, Negotiation>();
    if (negotiations) {
      for (const n of negotiations) {
        negMap.set(n.creator, n);
      }
    }

    for (const c of creators) {
      const neg = negMap.get(c.id) ?? null;
      const stage = computeStage(c, neg);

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
  };

  // Extract unique owners for filter
  const owners = [...new Set(cards.map((c) => c.owner).filter(Boolean))] as string[];

  return { cards, metrics, owners, isLoading };
}
