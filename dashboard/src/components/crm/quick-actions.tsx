"use client";

import { useState } from "react";
import { apiFetch } from "@/lib/api";
import {
  Dialog,
  DialogContent,
  DialogHeader,
  DialogTitle,
  DialogTrigger,
} from "@/components/ui/dialog";
import { Input } from "@/components/ui/input";
import {
  Mail,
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

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    setSaving(true);
    try {
      await apiFetch("/api/negotiations", {
        method: "POST",
        body: JSON.stringify({
          creator: creatorId,
          budget_limit: parseFloat(budget),
          budget_currency: currency,
          auto_approve_pct: 90,
          escalation_pct: 120,
        }),
      });
      onClose();
      onDone();
    } catch (err) {
      console.error("Failed to start negotiation:", err);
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

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    setSaving(true);
    try {
      await apiFetch("/api/meetings", {
        method: "POST",
        body: JSON.stringify({
          creator: creatorId,
          slots: [slot],
        }),
      });
      onClose();
      onDone();
    } catch (err) {
      console.error("Failed to schedule meeting:", err);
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

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    setSaving(true);
    try {
      await apiFetch("/api/contracts", {
        method: "POST",
        body: JSON.stringify({
          creator: creatorId,
          kind,
          amount: amount ? parseFloat(amount) : null,
          currency,
          terms: terms || null,
        }),
      });
      onClose();
      onDone();
    } catch (err) {
      console.error("Failed to draft contract:", err);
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
            <label className="text-sm font-medium">Amount</label>
            <Input
              type="number"
              value={amount}
              onChange={(e) => setAmount(e.target.value)}
              placeholder="Optional"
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

export function QuickActions({
  creatorId,
  onRefresh,
}: {
  creatorId: string;
  onRefresh: () => void;
}) {
  const [negOpen, setNegOpen] = useState(false);
  const [meetOpen, setMeetOpen] = useState(false);
  const [contractOpen, setContractOpen] = useState(false);
  const [note, setNote] = useState("");
  const [savingNote, setSavingNote] = useState(false);

  async function handleAddNote() {
    if (!note.trim()) return;
    setSavingNote(true);
    try {
      await apiFetch(`/api/pilot/creators/${creatorId}/notes`, {
        method: "POST",
        body: JSON.stringify({ name: note.trim() }),
      });
      setNote("");
      onRefresh();
    } catch (err) {
      console.error("Failed to add note:", err);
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
        <ActionButton
          icon={HandshakeIcon}
          label="Start Negotiation"
          onClick={() => setNegOpen(true)}
        />
        <ActionButton
          icon={Calendar}
          label="Schedule Meeting"
          onClick={() => setMeetOpen(true)}
        />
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
