import type { Creator, Negotiation, Meeting, Contract } from "@/lib/types";
import type { WorkflowStage } from "@/lib/constants";

/** Compute workflow stage from creator data + negotiation + meetings + contracts */
export function computeStage(
  creator: Creator,
  negotiation: Negotiation | null,
  meetings?: Meeting[],
  contracts?: Contract[],
): WorkflowStage {
  if (creator.stage === "closed") {
    return contracts?.some((c) => ["signed", "verified"].includes(c.status))
      ? "closed_won" : "closed_lost";
  }
  // Match _compute_workflow_stage in pilot_router.py, including NDA handling.
  const deals = contracts?.filter((c) => c.kind === "contract");
  if (deals?.some((c) => c.status === "verified")) return "closed_won";
  if (negotiation?.status === "agreed" || deals?.some((c) => c.status !== "expired")) {
    return "contracting";
  }
  if (meetings?.some((m) => ["proposed", "confirmed"].includes(m.status))) return "meeting";
  if (negotiation && negotiation.status !== "closed") return "negotiating";
  if (creator.last_inbound || ["review_needed", "reply_received"].includes(creator.stage)) {
    return "replied";
  }
  return creator.sent_count > 0 ? "outreach_sent" : "sourced";
}
