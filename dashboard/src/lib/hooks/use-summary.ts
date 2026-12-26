import useSWR from "swr";
import { fetcher } from "@/lib/api";
import type { Summary } from "@/lib/types";

export function useSummary() {
  return useSWR<Summary>("/api/pilot/summary", fetcher, {
    refreshInterval: 10000,
  });
}
