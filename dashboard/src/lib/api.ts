// In production, call the API directly (NEXT_PUBLIC_API_URL is the bare hostname).
// Locally, use empty BASE so requests go to /api/* on the dev server.
const raw = process.env.NEXT_PUBLIC_API_URL || "";
const BASE = raw ? (raw.startsWith("http") ? raw : `https://${raw}`) : "";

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
