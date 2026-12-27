"use client";

import Link from "next/link";
import { useCreator } from "@/lib/hooks/use-creators";
import { WORKFLOW_STAGE_COLORS, WORKFLOW_STAGE_LABELS } from "@/lib/constants";
import {
  Sheet,
  SheetContent,
  SheetHeader,
  SheetTitle,
} from "@/components/ui/sheet";
import { Badge } from "@/components/ui/badge";
import { Skeleton } from "@/components/ui/skeleton";
import type { Creator } from "@/lib/types";

type EnrichedCreator = Creator & {
  actions?: any[];
  events?: any[];
  milestones?: any[];
};

function formatDate(value: string | null): string {
  if (!value) return "\u2014";
  return new Date(value).toLocaleDateString();
}

export function CreatorSheet({
  creatorId,
  open,
  onClose,
}: {
  creatorId: string | null;
  open: boolean;
  onClose: () => void;
}) {
  const { data: creator, isLoading } = useCreator(creatorId ?? "") as {
    data: EnrichedCreator | undefined;
    isLoading: boolean;
  };

  const stage = creator?.workflow_stage ?? creator?.stage ?? "";

  return (
    <Sheet open={open} onOpenChange={(o) => !o && onClose()}>
      <SheetContent className="w-[400px] overflow-y-auto">
        <SheetHeader>
          <SheetTitle>{creator?.name ?? "Creator"}</SheetTitle>
        </SheetHeader>

        {isLoading ? (
          <div className="space-y-3 mt-4">
            <Skeleton className="h-4 w-full" />
            <Skeleton className="h-4 w-3/4" />
            <Skeleton className="h-20 w-full" />
          </div>
        ) : !creator ? (
          <p className="text-sm text-muted-foreground mt-4">Not found.</p>
        ) : (
          <div className="space-y-4 mt-4">
            {/* Info */}
            <div className="space-y-2 text-sm">
              <div className="flex justify-between">
                <span className="text-muted-foreground">Email</span>
                <span className="font-medium">{creator.email}</span>
              </div>
              <div className="flex justify-between">
                <span className="text-muted-foreground">Stage</span>
                <Badge className={WORKFLOW_STAGE_COLORS[stage] ?? ""}>
                  {WORKFLOW_STAGE_LABELS[stage] ?? stage.replace(/_/g, " ")}
                </Badge>
              </div>
              <div className="flex justify-between">
                <span className="text-muted-foreground">Batch</span>
                <span className="font-medium">{creator.batch}</span>
              </div>
              <div className="flex justify-between">
                <span className="text-muted-foreground">Last Sent</span>
                <span className="font-medium">{formatDate(creator.last_sent)}</span>
              </div>
              <div className="flex justify-between">
                <span className="text-muted-foreground">Next Action</span>
                <span className="font-medium">{creator.next_action}</span>
              </div>
            </div>

            {/* Recent activity */}
            {creator.actions && creator.actions.length > 0 && (
              <div>
                <h4 className="text-xs font-semibold text-muted-foreground uppercase mb-2">
                  Recent Activity
                </h4>
                <div className="space-y-2">
                  {creator.actions.slice(0, 5).map((a: any) => (
                    <div
                      key={a.id}
                      className="rounded-lg border p-2 text-xs space-y-0.5"
                    >
                      <div className="flex justify-between">
                        <span className="font-medium">{a.kind.replace(/_/g, " ")}</span>
                        <Badge variant="outline" className="text-[10px]">
                          {a.status}
                        </Badge>
                      </div>
                      <p className="text-muted-foreground">
                        {formatDate(a.created_at)}
                      </p>
                    </div>
                  ))}
                </div>
              </div>
            )}

            {/* Link to full detail */}
            <Link
              href={`/contacts/${creator.id}`}
              className="block text-center text-sm font-medium text-forest hover:underline pt-2"
            >
              View full profile &rarr;
            </Link>
          </div>
        )}
      </SheetContent>
    </Sheet>
  );
}
