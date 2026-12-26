import useSWR from "swr";
import { fetcher } from "@/lib/api";
import type { Action } from "@/lib/types";

export function useActions(status?: string) {
  const params = status ? `?status=${status}` : "";
  return useSWR<Action[]>(`/api/pilot/actions${params}`, fetcher, {
    refreshInterval: 10000,
  });
}
