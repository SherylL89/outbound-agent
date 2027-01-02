import useSWR from "swr";
import { fetcher } from "@/lib/api";
import type { Action, Creator, Milestone } from "@/lib/types";

export function useCreators(stage?: string) {
  const params = stage ? `?stage=${stage}` : "";
  return useSWR<Creator[]>(`/api/pilot/creators${params}`, fetcher, {
    refreshInterval: 10000,
  });
}

export function useCreator(id: string) {
  return useSWR<Creator & { actions: Action[]; milestones: Milestone[] }>(id ? `/api/pilot/creators/${id}` : null, fetcher);
}
