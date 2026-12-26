import useSWR from "swr";
import { fetcher } from "@/lib/api";
import type { Contract } from "@/lib/types";

export function useContractsForCreator(creatorId: string) {
  return useSWR<Contract[]>(
    creatorId ? `/api/contracts/creator/${creatorId}` : null,
    fetcher,
  );
}
