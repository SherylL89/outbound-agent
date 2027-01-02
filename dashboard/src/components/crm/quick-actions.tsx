"use client";

import { useState, useEffect, useRef } from "react";
import { apiFetch } from "@/lib/api";
import type { WorkflowStage } from "@/lib/constants";
import { useNegotiationForCreator } from "@/lib/hooks/use-negotiations";
import {
  Dialog,
  DialogContent,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";
import { Input } from "@/components/ui/input";
import {
  HandshakeIcon,
  Calendar,
  FileText,
  StickyNote,
} from "lucide-react";

function ActionButton({
  icon: Icon,
  label,
  onClick,
}: {
  icon: React.ElementType;
  label: string;
  onClick: () => void;
}) {
  return (
    <button
      onClick={onClick}
      className="flex items-center gap-2 rounded-lg border px-3 py-2 text-sm font-medium transition-colors hover:bg-muted w-full text-left"
    >
      <Icon className="h-4 w-4 text-muted-foreground shrink-0" />
      {label}
    </button>
  );
}

function ErrorMessage({ message }: { message: string }) {
  return <p className="text-xs text-destructive mt-1">{message}</p>;
}

function NegotiationDialog({
  creatorId,
  open,
  onClose,
  onDone,
}: {
  creatorId: string;
  open: boolean;
  onClose: () => void;
  onDone: () => void;
}) {
  const [budget, setBudget] = useState("5000");
  const [currency, setCurrency] = useState("USD");
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    setSaving(true);
    setError(null);
    try {
      await apiFetch("/api/negotiations", {
        method: "POST",
        body: JSON.stringify({
          creator: creatorId,
          budget_limit: parseFloat(budget),
          budget_currency: currency,
        }),
      });
      onClose();
      onDone();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to start negotiation");
    } finally {
      setSaving(false);
    }
  }

  return (
    <Dialog open={open} onOpenChange={(o) => !o && onClose()}>
      <DialogContent>
        <DialogHeader>
          <DialogTitle>Start Negotiation</DialogTitle>
        </DialogHeader>
        <form onSubmit={handleSubmit} className="space-y-4">
          <div className="space-y-2">
            <label className="text-sm font-medium">Budget Limit</label>
            <Input
              type="number"
              value={budget}
              onChange={(e) => setBudget(e.target.value)}
              required
            />
          </div>
          <div className="space-y-2">
            <label className="text-sm font-medium">Currency</label>
            <Input
              value={currency}
              onChange={(e) => setCurrency(e.target.value)}
            />
          </div>
          {error && <ErrorMessage message={error} />}
          <div className="flex justify-end gap-2">
            <button
              type="button"
              onClick={onClose}
              className="rounded-lg px-4 py-2 text-sm text-muted-foreground hover:bg-muted"
            >
              Cancel
            </button>
            <button
              type="submit"
              disabled={saving}
              className="rounded-lg px-4 py-2 text-sm font-medium disabled:opacity-50"
              style={{ background: "var(--lime)", color: "var(--on-lime)" }}
            >
              {saving ? "Starting\u2026" : "Start Negotiation"}
            </button>
          </div>
        </form>
      </DialogContent>
    </Dialog>
  );
}

function MeetingDialog({
  creatorId,
  open,
  onClose,
  onDone,
}: {
  creatorId: string;
  open: boolean;
  onClose: () => void;
  onDone: () => void;
}) {
  const [slot, setSlot] = useState("");
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    setSaving(true);
    setError(null);
    try {
      await apiFetch("/api/meetings", {
        method: "POST",
        body: JSON.stringify({
          creator: creatorId,
          slots: [new Date(slot).toISOString()],
        }),
      });
      onClose();
      onDone();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to schedule meeting");
    } finally {
      setSaving(false);
    }
  }

  return (
    <Dialog open={open} onOpenChange={(o) => !o && onClose()}>
      <DialogContent>
        <DialogHeader>
          <DialogTitle>Schedule Meeting</DialogTitle>
        </DialogHeader>
        <form onSubmit={handleSubmit} className="space-y-4">
          <div className="space-y-2">
            <label className="text-sm font-medium">Proposed Time</label>
            <Input
              type="datetime-local"
              value={slot}
              onChange={(e) => setSlot(e.target.value)}
              required
            />
          </div>
          {error && <ErrorMessage message={error} />}
          <div className="flex justify-end gap-2">
            <button
              type="button"
              onClick={onClose}
              className="rounded-lg px-4 py-2 text-sm text-muted-foreground hover:bg-muted"
            >
              Cancel
            </button>
            <button
              type="submit"
              disabled={saving}
              className="rounded-lg px-4 py-2 text-sm font-medium disabled:opacity-50"
              style={{ background: "var(--lime)", color: "var(--on-lime)" }}
            >
              {saving ? "Scheduling\u2026" : "Schedule Meeting"}
            </button>
          </div>
        </form>
      </DialogContent>
    </Dialog>
  );
}

function ContractDialog({
  creatorId,
  open,
  onClose,
  onDone,
}: {
  creatorId: string;
  open: boolean;
  onClose: () => void;
  onDone: () => void;
}) {
  const [kind, setKind] = useState<"nda" | "contract">("contract");
  const [amount, setAmount] = useState("");
  const [currency, setCurrency] = useState("USD");
  const [terms, setTerms] = useState("");
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [prefilledNegId, setPrefilledNegId] = useState<string | null>(null);

  const { data: negotiation } = useNegotiationForCreator(creatorId);
  const hasPrefilledRef = useRef(false);

  // Reset form when dialog closes
  useEffect(() => {
    if (!open) {
      hasPrefilledRef.current = false;
      setAmount("");
      setCurrency("USD");
      setKind("contract");
      setTerms("");
      setError(null);
      setPrefilledNegId(null);
    }
  }, [open]);

  // Pre-fill from agreed negotiation when dialog opens (or once negotiation data arrives)
  useEffect(() => {
    if (open && !hasPrefilledRef.current && negotiation?.status === "agreed" && negotiation.rounds?.length) {
      const agreedRound = [...negotiation.rounds].reverse().find((r) => r.state === "agreed");
      if (agreedRound) {
        setAmount(String(agreedRound.amount));
        setCurrency(agreedRound.currency);
        setPrefilledNegId(negotiation.id);
        hasPrefilledRef.current = true;
      }
    }
  }, [open, negotiation]);

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    setSaving(true);
    setError(null);
    try {
      await apiFetch("/api/contracts", {
        method: "POST",
        body: JSON.stringify({
          creator: creatorId,
          kind,
          amount: amount ? parseFloat(amount) : null,
          currency,
          terms: terms.trim() ? { notes: terms.trim() } : null,
          negotiation_id: prefilledNegId ?? undefined,
        }),
      });
      onClose();
      onDone();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to draft contract");
    } finally {
      setSaving(false);
    }
  }

  return (
    <Dialog open={open} onOpenChange={(o) => !o && onClose()}>
      <DialogContent>
        <DialogHeader>
          <DialogTitle>Draft Contract</DialogTitle>
        </DialogHeader>
        <form onSubmit={handleSubmit} className="space-y-4">
          <div className="space-y-2">
            <label className="text-sm font-medium">Type</label>
            <div className="flex gap-2">
              {(["nda", "contract"] as const).map((k) => (
                <button
                  key={k}
                  type="button"
                  onClick={() => setKind(k)}
                  className="rounded-full px-3 py-1 text-sm font-medium transition-colors"
                  style={
                    kind === k
                      ? { background: "var(--lime)", color: "var(--on-lime)" }
                      : { background: "var(--muted)" }
                  }
                >
                  {k.toUpperCase()}
                </button>
              ))}
            </div>
          </div>
          <div className="space-y-2">
            <label className="text-sm font-medium">
              Amount
              {prefilledNegId && (
                <span className="ml-2 text-xs font-normal text-muted-foreground">
                  (pre-filled from agreed negotiation)
                </span>
              )}
            </label>
            <Input
              type="number"
              value={amount}
              onChange={(e) => setAmount(e.target.value)}
              placeholder="Optional"
            />
          </div>
          <div className="space-y-2">
            <label className="text-sm font-medium">Currency</label>
            <Input
              value={currency}
              onChange={(e) => setCurrency(e.target.value)}
            />
          </div>
          <div className="space-y-2">
            <label className="text-sm font-medium">Terms</label>
            <textarea
              value={terms}
              onChange={(e) => setTerms(e.target.value)}
              placeholder="Contract terms..."
              className="w-full rounded-lg border bg-background px-3 py-2 text-sm min-h-[80px]"
            />
          </div>
          {error && <ErrorMessage message={error} />}
          <div className="flex justify-end gap-2">
            <button
              type="button"
              onClick={onClose}
              className="rounded-lg px-4 py-2 text-sm text-muted-foreground hover:bg-muted"
            >
              Cancel
            </button>
            <button
              type="submit"
              disabled={saving}
              className="rounded-lg px-4 py-2 text-sm font-medium disabled:opacity-50"
              style={{ background: "var(--lime)", color: "var(--on-lime)" }}
            >
              {saving ? "Drafting\u2026" : "Draft Contract"}
            </button>
          </div>
        </form>
      </DialogContent>
    </Dialog>
  );
}

const NEGOTIATION_BLOCKED_STAGES: Array<WorkflowStage | string> = [
  "negotiating",
  "meeting",
  "contracting",
  "closed_won",
  "closed_lost",
];

export function QuickActions({
  creatorId,
  currentStage,
  hasActiveNegotiation,
  onRefresh,
}: {
  creatorId: string;
  currentStage?: WorkflowStage | string | null;
  hasActiveNegotiation?: boolean;
  onRefresh: () => void;
}) {
  const [negOpen, setNegOpen] = useState(false);
  const [meetOpen, setMeetOpen] = useState(false);
  const [contractOpen, setContractOpen] = useState(false);
  const [note, setNote] = useState("");
  const [savingNote, setSavingNote] = useState(false);
  const [noteError, setNoteError] = useState<string | null>(null);

  const canStartNegotiation =
    !hasActiveNegotiation &&
    !NEGOTIATION_BLOCKED_STAGES.includes(currentStage ?? "");

  const canScheduleMeeting = currentStage !== "meeting";

  async function handleAddNote() {
    if (!note.trim()) return;
    setSavingNote(true);
    setNoteError(null);
    try {
      await apiFetch(`/api/pilot/creators/${creatorId}/notes`, {
        method: "POST",
        body: JSON.stringify({ name: note.trim() }),
      });
      setNote("");
      onRefresh();
    } catch (err) {
      setNoteError(err instanceof Error ? err.message : "Failed to add note");
    } finally {
      setSavingNote(false);
    }
  }

  return (
    <div className="space-y-2">
      <h4 className="text-xs font-semibold text-muted-foreground uppercase">
        Quick Actions
      </h4>
      <div className="space-y-1.5">
        {canStartNegotiation && (
          <ActionButton
            icon={HandshakeIcon}
            label="Start Negotiation"
            onClick={() => setNegOpen(true)}
          />
        )}
        {canScheduleMeeting && (
          <ActionButton
            icon={Calendar}
            label="Schedule Meeting"
            onClick={() => setMeetOpen(true)}
          />
        )}
        <ActionButton
          icon={FileText}
          label="Draft Contract"
          onClick={() => setContractOpen(true)}
        />
      </div>

      {/* Inline note */}
      <div className="flex gap-2 pt-1">
        <Input
          value={note}
          onChange={(e) => setNote(e.target.value)}
          placeholder="Add a note..."
          className="text-sm"
          onKeyDown={(e) => e.key === "Enter" && handleAddNote()}
        />
        <button
          onClick={handleAddNote}
          disabled={savingNote || !note.trim()}
          className="shrink-0 rounded-lg border px-3 py-2 text-sm font-medium transition-colors hover:bg-muted disabled:opacity-50"
        >
          <StickyNote className="h-4 w-4" />
        </button>
      </div>
      {noteError && <ErrorMessage message={noteError} />}

      {/* Dialogs */}
      <NegotiationDialog
        creatorId={creatorId}
        open={negOpen}
        onClose={() => setNegOpen(false)}
        onDone={onRefresh}
      />
      <MeetingDialog
        creatorId={creatorId}
        open={meetOpen}
        onClose={() => setMeetOpen(false)}
        onDone={onRefresh}
      />
      <ContractDialog
        creatorId={creatorId}
        open={contractOpen}
        onClose={() => setContractOpen(false)}
        onDone={onRefresh}
      />
    </div>
  );
}
