// Client fetches go through the Next.js rewrite proxy (/api/* → backend),
// so BASE should be empty on the client. NEXT_PUBLIC_API_URL is only used
// by next.config.ts to configure the rewrite destination.
const BASE = "";

export class ApiError extends Error {
  constructor(
    public status: number,
    message: string,
  ) {
    super(message);
  }
}

export async function apiFetch<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${BASE}${path}`, {
    headers: { "Content-Type": "application/json" },
    ...init,
  });
  if (!res.ok) {
    const text = await res.text();
    throw new ApiError(res.status, text);
  }
  return res.json();
}

export function fetcher<T>(path: string): Promise<T> {
  return apiFetch<T>(path);
}
