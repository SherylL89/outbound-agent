"use client";

import type { PipelineCard } from "@/lib/hooks/use-pipeline";

function formatDate(value: string | null): string {
  if (!value) return "\u2014";
  return new Date(value).toLocaleDateString();
}

export function CreatorCard({
  card,
  onClick,
}: {
  card: PipelineCard;
  onClick: () => void;
}) {
  return (
    <button
      className="w-full space-y-1.5 rounded-xl border bg-card p-4 text-left shadow-panel transition-colors hover:border-forest/50"
      onClick={onClick}
    >
      <span className="flex items-center justify-between">
        <span className="text-sm font-semibold truncate">{card.name}</span>
        {card.owner && (
          <span className="max-w-20 truncate text-xs text-muted-foreground bg-muted rounded-full px-1.5 py-0.5 shrink-0 ml-1">
            {card.owner}
          </span>
        )}
      </span>
      <span className="block text-xs text-muted-foreground truncate">{card.email}</span>
      <span className="flex items-center justify-between text-xs text-muted-foreground mt-3 border-t pt-3">
        <span className="truncate">{card.nextAction}</span>
        <span className="shrink-0 ml-2">{formatDate(card.nextDue)}</span>
      </span>
    </button>
  );
}
