"use client";

import { CRM_STAGES, CRM_STAGE_LABELS, CRM_STAGE_DOT_COLORS, type WorkflowStage } from "@/lib/constants";
import { Check } from "lucide-react";

export function StageStepper({ currentStage }: { currentStage: WorkflowStage }) {
  const currentIdx = CRM_STAGES.indexOf(currentStage);

  return (
    <div className="space-y-1">
      {CRM_STAGES.map((stage, i) => {
        const isCurrent = stage === currentStage;
        const isPast = i < currentIdx;
        const dotColor = CRM_STAGE_DOT_COLORS[stage] ?? "bg-gray-300";

        return (
          <div key={stage} className="flex items-center gap-2.5">
            <div
              className={`flex h-5 w-5 shrink-0 items-center justify-center rounded-full text-[10px] font-bold ${
                isCurrent
                  ? `${dotColor} text-white`
                  : isPast
                    ? "bg-emerald-500 text-white"
                    : "bg-muted text-muted-foreground"
              }`}
            >
              {isPast ? <Check className="h-3 w-3" /> : null}
            </div>
            <span
              className={`text-xs ${
                isCurrent
                  ? "font-semibold text-foreground"
                  : isPast
                    ? "text-muted-foreground line-through"
                    : "text-muted-foreground"
              }`}
            >
              {CRM_STAGE_LABELS[stage]}
            </span>
          </div>
        );
      })}
    </div>
  );
}
