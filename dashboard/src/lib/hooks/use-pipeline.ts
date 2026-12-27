import useSWR from "swr";
import { fetcher } from "@/lib/api";
import type { Creator, Negotiation, Meeting, Contract } from "@/lib/types";
import type { CrmStage } from "@/lib/constants";

export interface PipelineCard {
  id: string;
  name: string;
  email: string;
  stage: CrmStage;
  nextAction: string;
  nextDue: string | null;
  pendingActions: number;
  batch: string;
}

/** Compute CRM stage from creator data + related records */
function computeStage(
  creator: Creator,
  negotiation: Negotiation | null,
  meetings: Meeting[],
  contracts: Contract[],
): CrmStage {
  // Closed states
  if (creator.stage === "closed") {
    const hasSignedContract = contracts.some((c) => c.status === "signed" || c.status === "verified");
    return hasSignedContract ? "closed_won" : "closed_lost";
  }

  // Contract pending
  if (contracts.some((c) => ["draft", "sent", "viewed"].includes(c.status))) {
    return "contract_pending";
  }

  // Meeting scheduled
  if (meetings.some((m) => m.status === "confirmed" || m.status === "proposed")) {
    return "meeting_scheduled";
  }

  // Negotiating
  if (negotiation && !["closed", "agreed"].includes(negotiation.status)) {
    return "negotiating";
  }

  // Map creator.stage directly for early stages
  if (creator.stage === "review_needed") return "review_needed";
  if (creator.stage === "reply_received") return "reply_received";

  return "outreach";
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
      // We don't have per-creator meetings/contracts in bulk yet, so pass empty arrays
      // The stage computation will fall through to the simpler logic
      const stage = computeStage(c, neg, [], []);

      cards.push({
        id: c.id,
        name: c.name,
        email: c.email,
        stage,
        nextAction: c.next_action,
        nextDue: c.next_due,
        pendingActions: 0,
        batch: c.batch,
      });
    }
  }

  return { cards, isLoading };
}
