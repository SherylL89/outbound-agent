import useSWR from "swr";
import { fetcher } from "@/lib/api";
import type { Template } from "@/lib/types";

export function useTemplateClients() {
  return useSWR<string[]>("/api/templates/clients", fetcher);
}

export function useTemplates(client: string) {
  return useSWR<Template[]>(
    client ? `/api/templates/${client}` : null,
    fetcher,
  );
}
