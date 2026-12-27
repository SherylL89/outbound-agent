"use client";

import { useState } from "react";
import { CRM_STAGES, CRM_STAGE_LABELS, CRM_STAGE_DOT_COLORS } from "@/lib/constants";
import type { PipelineCard } from "@/lib/hooks/use-pipeline";
import { Badge } from "@/components/ui/badge";
import { Skeleton } from "@/components/ui/skeleton";
import { CreatorCard } from "./creator-card";
import { CreatorSheet } from "./creator-sheet";

export function PipelineBoard({
  cards,
  isLoading,
}: {
  cards: PipelineCard[];
  isLoading: boolean;
}) {
  const [sheetCreatorId, setSheetCreatorId] = useState<string | null>(null);

  if (isLoading) {
    return (
      <div className="flex gap-4 overflow-x-auto pb-4">
        {CRM_STAGES.map((stage) => (
          <div key={stage} className="flex min-w-[220px] flex-1 flex-col gap-2">
            <div className="flex items-center gap-2 pb-2">
              <Skeleton className="h-3 w-3 rounded-full" />
              <Skeleton className="h-4 w-24" />
              <Skeleton className="ml-auto h-5 w-6 rounded-full" />
            </div>
            {Array.from({ length: 2 }).map((_, i) => (
              <Skeleton key={i} className="h-20 w-full rounded-xl" />
            ))}
          </div>
        ))}
      </div>
    );
  }

  // Group cards by stage
  const grouped = new Map<string, PipelineCard[]>();
  for (const stage of CRM_STAGES) {
    grouped.set(stage, []);
  }
  for (const card of cards) {
    const list = grouped.get(card.stage);
    if (list) {
      list.push(card);
    } else {
      grouped.get("outreach")!.push(card);
    }
  }

  return (
    <>
      <div className="flex gap-4 overflow-x-auto pb-4">
        {CRM_STAGES.map((stage) => {
          const stageCards = grouped.get(stage) ?? [];
          const dotColor = CRM_STAGE_DOT_COLORS[stage] ?? "bg-gray-400";
          return (
            <div key={stage} className="flex min-w-[220px] flex-1 flex-col gap-2">
              <div className="flex items-center gap-2 pb-2">
                <span className={`inline-block h-3 w-3 rounded-full ${dotColor}`} />
                <h3 className="text-sm font-semibold">
                  {CRM_STAGE_LABELS[stage] ?? stage}
                </h3>
                <Badge variant="secondary" className="ml-auto text-[10px]">
                  {stageCards.length}
                </Badge>
              </div>
              <div className="flex flex-col gap-2">
                {stageCards.length === 0 ? (
                  <p className="py-4 text-center text-xs text-muted-foreground">
                    None
                  </p>
                ) : (
                  stageCards.map((card) => (
                    <CreatorCard
                      key={card.id}
                      card={card}
                      onClick={() => setSheetCreatorId(card.id)}
                    />
                  ))
                )}
              </div>
            </div>
          );
        })}
      </div>

      <CreatorSheet
        creatorId={sheetCreatorId}
        open={sheetCreatorId !== null}
        onClose={() => setSheetCreatorId(null)}
      />
    </>
  );
}
