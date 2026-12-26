import useSWR from "swr";
import { fetcher } from "@/lib/api";
import type { Meeting } from "@/lib/types";

export function useMeetings() {
  return useSWR<Meeting[]>("/api/meetings/pending", fetcher, {
    refreshInterval: 10000,
  });
}

export function useMeetingsForCreator(creatorId: string) {
  return useSWR<Meeting[]>(
    creatorId ? `/api/meetings/creator/${creatorId}` : null,
    fetcher,
  );
}
