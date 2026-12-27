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
import { Plus } from "lucide-react";

export function AddCreatorDialog({ onCreated }: { onCreated: () => void }) {
  const [open, setOpen] = useState(false);
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [batch, setBatch] = useState("manual");
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    if (!name.trim() || !email.trim()) return;

    setSaving(true);
    setError("");
    try {
      await apiFetch("/api/pilot/creators", {
        method: "POST",
        body: JSON.stringify({ name: name.trim(), email: email.trim(), batch }),
      });
      setOpen(false);
      setName("");
      setEmail("");
      setBatch("manual");
      onCreated();
    } catch (err: any) {
      setError(err.message || "Failed to create creator");
    } finally {
      setSaving(false);
    }
  }

  return (
    <Dialog open={open} onOpenChange={setOpen}>
      <DialogTrigger
        render={
          <button
            className="inline-flex items-center gap-2 rounded-full px-4 py-2 text-sm font-medium transition-colors"
            style={{ background: "var(--lime)", color: "var(--on-lime)" }}
          />
        }
      >
        <Plus className="h-4 w-4" />
        Add Creator
      </DialogTrigger>
      <DialogContent>
        <DialogHeader>
          <DialogTitle>Add Creator</DialogTitle>
        </DialogHeader>
        <form onSubmit={handleSubmit} className="space-y-4">
          <div className="space-y-2">
            <label className="text-sm font-medium">Name</label>
            <Input
              value={name}
              onChange={(e) => setName(e.target.value)}
              placeholder="Creator name"
              required
            />
          </div>
          <div className="space-y-2">
            <label className="text-sm font-medium">Email</label>
            <Input
              type="email"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              placeholder="creator@example.com"
              required
            />
          </div>
          <div className="space-y-2">
            <label className="text-sm font-medium">Batch</label>
            <Input
              value={batch}
              onChange={(e) => setBatch(e.target.value)}
              placeholder="Batch name"
            />
          </div>
          {error && (
            <p className="text-sm text-red-600">{error}</p>
          )}
          <div className="flex justify-end gap-2">
            <button
              type="button"
              onClick={() => setOpen(false)}
              className="rounded-lg px-4 py-2 text-sm font-medium text-muted-foreground hover:bg-muted"
            >
              Cancel
            </button>
            <button
              type="submit"
              disabled={saving}
              className="rounded-lg px-4 py-2 text-sm font-medium transition-colors disabled:opacity-50"
              style={{ background: "var(--lime)", color: "var(--on-lime)" }}
            >
              {saving ? "Adding\u2026" : "Add Creator"}
            </button>
          </div>
        </form>
      </DialogContent>
    </Dialog>
  );
}
