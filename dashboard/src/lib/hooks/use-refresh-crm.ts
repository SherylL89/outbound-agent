import { useSWRConfig } from "swr";

// Include filtered lists, details, summary, and the pipeline's fallback queries.
export function useRefreshCrm() {
  const { mutate } = useSWRConfig();
  return () => mutate((key) => {
    const path = Array.isArray(key) ? key[0] : key;
    return typeof path === "string" &&
      /^\/api\/(pilot|negotiations|meetings|contracts)(?:[/?]|$)/.test(path);
  });
}
