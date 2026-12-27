"use client";

import type { PipelineCard } from "@/lib/hooks/use-pipeline";
import { Card, CardContent } from "@/components/ui/card";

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
    <Card
      className="cursor-pointer rounded-xl transition-all hover:shadow-md"
      onClick={onClick}
    >
      <CardContent className="space-y-1.5 p-3">
        <div className="flex items-center justify-between">
          <p className="text-sm font-medium truncate">{card.name}</p>
          {card.owner && (
            <span className="text-[10px] text-muted-foreground bg-muted rounded-full px-1.5 py-0.5 shrink-0 ml-1">
              {card.owner}
            </span>
          )}
        </div>
        <p className="text-xs text-muted-foreground truncate">{card.email}</p>
        <div className="flex items-center justify-between text-xs text-muted-foreground pt-1">
          <span className="truncate">{card.nextAction}</span>
          <span className="shrink-0 ml-2">{formatDate(card.nextDue)}</span>
        </div>
      </CardContent>
    </Card>
  );
}
