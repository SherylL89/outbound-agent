"use client";

import { useState } from "react";
import { Mail, HandshakeIcon, Calendar, FileText, Flag } from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { STATUS_COLORS } from "@/lib/constants";
import { apiFetch } from "@/lib/api";
import type { TimelineEntry, TimelineEntryKind } from "@/lib/hooks/use-creator-timeline";
import type { Action, NegotiationRound, Meeting, Contract } from "@/lib/types";

const KIND_ICONS: Record<TimelineEntryKind, React.ElementType> = {
  email: Mail,
  negotiation: HandshakeIcon,
  meeting: Calendar,
  contract: FileText,
  milestone: Flag,
};

const KIND_COLORS: Record<TimelineEntryKind, string> = {
  email: "bg-blue-100 text-blue-700",
  negotiation: "bg-purple-100 text-purple-700",
  meeting: "bg-indigo-100 text-indigo-700",
  contract: "bg-orange-100 text-orange-700",
  milestone: "bg-lime-100 text-lime-700",
};

function formatDate(value: string): string {
  if (!value) return "";
  return new Date(value).toLocaleString();
}

function InlineButton({
  label,
  onClick,
  disabled,
}: {
  label: string;
  onClick?: () => void;
  disabled?: boolean;
}) {
  return (
    <button
      onClick={onClick}
      disabled={disabled}
      className="rounded-md border px-2 py-0.5 text-xs font-medium transition-colors hover:bg-muted disabled:opacity-50"
    >
      {label}
    </button>
  );
}

function useTimelineAction(path: string, onRefresh: () => void) {
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function submit(endpoint: string, body?: object) {
    setLoading(true);
    setError(null);
    try {
      await apiFetch(`${path}/${endpoint}`, {
        method: "POST",
        body: body ? JSON.stringify(body) : undefined,
      });
      onRefresh();
    } catch (err) {
      setError(err instanceof Error && err.message ? err.message : "Action failed");
    } finally {
      setLoading(false);
    }
  }

  return { loading, error, submit };
}

function EmailActions({
  action,
  onRefresh,
}: {
  action: Action;
  onRefresh: () => void;
}) {
  const { loading, error, submit } = useTimelineAction(`/api/pilot/actions/${action.id}`, onRefresh);

  if (action.status !== "pending") return null;

  return (
    <div className="flex flex-wrap gap-2 mt-2">
      {error && <span role="alert" className="text-xs text-red-600">{error}</span>}
      <InlineButton label="Approve" onClick={() => submit("approve", { actor: "dashboard" })} disabled={loading} />
    </div>
  );
}

function NegotiationActions({
  round,
  isLatest,
  negotiationId,
  onRefresh,
}: {
  round: NegotiationRound;
  isLatest: boolean;
  negotiationId: string;
  onRefresh: () => void;
}) {
  const { loading, error, submit: action } = useTimelineAction(`/api/negotiations/${negotiationId}`, onRefresh);

  if (!isLatest) return null;
  // negotiator.py writes round states: quote, counter, revised, agreed
  if (!["quote", "revised", "counter"].includes(round.state)) return null;

  return (
    <div className="flex flex-wrap gap-2 mt-2">
      {error && <span role="alert" className="text-xs text-red-600">{error}</span>}
      {(round.state === "quote" || round.state === "revised") && (
        <>
          <InlineButton
            label="Agree"
            onClick={() => action("agree", { actor: "dashboard" })}
            disabled={loading}
          />
          <InlineButton
            label="Counter"
            onClick={() =>
              action("counter", {
                amount: round.amount * 0.9,
                currency: round.currency,
                actor: "dashboard",
                notes: "Counter offer",
              })
            }
            disabled={loading}
          />
          <InlineButton
            label="Escalate"
            onClick={() =>
              action("escalate", { actor: "dashboard", reason: "Needs review" })
            }
            disabled={loading}
          />
        </>
      )}
    </div>
  );
}

function MeetingActions({
  meeting,
  onRefresh,
}: {
  meeting: Meeting;
  onRefresh: () => void;
}) {
  const { loading, error, submit: action } = useTimelineAction(`/api/meetings/${meeting.id}`, onRefresh);

  if (meeting.status === "proposed") {
    const slots = meeting.slots ?? [];
    return (
      <div className="flex flex-wrap gap-2 mt-2">
        {error && <span role="alert" className="text-xs text-red-600">{error}</span>}
        {slots.length === 0 && <InlineButton label="Confirm" disabled />}
        {slots.map((slot) => (
          <InlineButton
            key={slot}
            label={`Confirm ${formatDate(slot)}`}
            onClick={() => action("confirm", { slot })}
            disabled={loading}
          />
        ))}
      </div>
    );
  }

  if (meeting.status === "confirmed") {
    return (
      <div className="flex flex-wrap gap-2 mt-2">
        {error && <span role="alert" className="text-xs text-red-600">{error}</span>}
        <InlineButton
          label="Complete"
          onClick={() =>
            action("complete", { outcome: "Meeting completed", pricing_discussed: false })
          }
          disabled={loading}
        />
        <span className="self-center text-xs text-muted-foreground">
          To reschedule, contact the attendee directly.
        </span>
      </div>
    );
  }

  return null;
}

function ContractActions({
  contract,
  onRefresh,
}: {
  contract: Contract;
  onRefresh: () => void;
}) {
  const { loading, error, submit: action } = useTimelineAction(`/api/contracts/${contract.id}`, onRefresh);

  if (contract.status === "draft") {
    return (
      <div className="flex flex-wrap gap-2 mt-2">
        {error && <span role="alert" className="text-xs text-red-600">{error}</span>}
        <InlineButton label="Send" onClick={() => action("send", { method: "email" })} disabled={loading} />
      </div>
    );
  }

  if (contract.status === "sent" || contract.status === "viewed") {
    return (
      <div className="flex flex-wrap gap-2 mt-2">
        {error && <span role="alert" className="text-xs text-red-600">{error}</span>}
        <InlineButton label="Nudge" onClick={() => action("nudge")} disabled={loading} />
      </div>
    );
  }

  if (contract.status === "signed") {
    return (
      <div className="flex flex-wrap gap-2 mt-2">
        {error && <span role="alert" className="text-xs text-red-600">{error}</span>}
        <InlineButton
          label="Verify"
          onClick={() => action("verify", { actor: "dashboard", evidence: "Verified via dashboard" })}
          disabled={loading}
        />
      </div>
    );
  }

  return null;
}

export function ActivityTimeline({
  entries,
  negotiationId,
  onRefresh,
}: {
  entries: TimelineEntry[];
  negotiationId?: string;
  onRefresh?: () => void;
}) {
  const refresh = onRefresh ?? (() => {});
  const maxNegSeq = entries.reduce(
    (max, entry) => entry.kind === "negotiation"
      ? Math.max(max, (entry.data as NegotiationRound).seq)
      : max,
    0,
  );

  if (entries.length === 0) {
    return (
      <p className="py-8 text-center text-sm text-muted-foreground">
        No activity yet.
      </p>
    );
  }

  return (
    <div className="space-y-0">
      {entries.map((entry) => {
        const Icon = KIND_ICONS[entry.kind];
        const iconColor = KIND_COLORS[entry.kind];
        const round = entry.kind === "negotiation" ? (entry.data as NegotiationRound) : null;
        const meeting = entry.kind === "meeting" ? (entry.data as Meeting) : null;
        const showOutcome = meeting?.outcome && meeting.status === "completed";

        return (
          <div
            key={entry.id}
            className="flex gap-3 border-l border-border pl-4 pb-6 last:pb-0 last:border-transparent"
          >
            <div
              className={`-ml-8 flex size-8 ring-4 ring-card shrink-0 items-center justify-center rounded-full ${iconColor}`}
            >
              <Icon className="h-3.5 w-3.5" />
            </div>
            <div className="flex-1 min-w-0 space-y-1.5">
              <div className="flex items-center gap-2">
                <span className="text-sm font-medium">{entry.title}</span>
                <Badge
                  variant="outline"
                  className={`text-xs ${STATUS_COLORS[entry.status] ?? ""}`}
                >
                  {entry.status}
                </Badge>
              </div>
              {entry.description && !showOutcome && (
                <p className="text-xs text-muted-foreground">
                  {entry.description}
                </p>
              )}
              {/* Meeting outcome / notes */}
              {showOutcome && (
                <div className="mt-1 rounded-lg border bg-muted/30 p-2 text-xs">
                  <span className="font-medium">Notes: </span>
                  {meeting!.outcome}
                </div>
              )}
              {entry.date && (
                <p className="text-[11px] text-muted-foreground">
                  {formatDate(entry.date)}
                </p>
              )}
              {/* Inline actions */}
              {onRefresh && entry.kind === "email" && (
                <EmailActions action={entry.data as Action} onRefresh={refresh} />
              )}
              {onRefresh && round && negotiationId && (
                <NegotiationActions
                  round={round}
                  isLatest={round.seq === maxNegSeq}
                  negotiationId={negotiationId}
                  onRefresh={refresh}
                />
              )}
              {onRefresh && entry.kind === "meeting" && (
                <MeetingActions meeting={entry.data as Meeting} onRefresh={refresh} />
              )}
              {onRefresh && entry.kind === "contract" && (
                <ContractActions contract={entry.data as Contract} onRefresh={refresh} />
              )}
            </div>
          </div>
        );
      })}
    </div>
  );
}
