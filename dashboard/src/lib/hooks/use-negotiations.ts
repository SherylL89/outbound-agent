import useSWR from "swr";
import { fetcher } from "@/lib/api";
import type { Negotiation } from "@/lib/types";

export function useNegotiations() {
  return useSWR<Negotiation[]>("/api/negotiations", fetcher, {
    refreshInterval: 10000,
  });
}

export function useNegotiation(id: string) {
  return useSWR<Negotiation>(id ? `/api/negotiations/${id}` : null, fetcher);
}

export function useNegotiationForCreator(creatorId: string) {
  return useSWR<Negotiation | null>(
    creatorId ? `/api/negotiations/creator/${creatorId}` : null,
    fetcher,
  );
}
