const API_BASE = import.meta.env.VITE_API_URL ?? "";

export class ApiError extends Error {
  status: number;
  details: unknown;

  constructor(status: number, details: unknown) {
    super(readError(details));
    this.name = "ApiError";
    this.status = status;
    this.details = details;
  }
}

export async function api<T>(path: string, options: RequestInit = {}): Promise<T> {
  const headers = new Headers(options.headers);
  if (options.body && !(options.body instanceof FormData)) {
    headers.set("Content-Type", "application/json");
  }
  const method = (options.method ?? "GET").toUpperCase();
  if (!["GET", "HEAD", "OPTIONS"].includes(method)) {
    const csrf = cookie("csrftoken");
    if (csrf) headers.set("X-CSRFToken", csrf);
  }
  const response = await fetch(`${API_BASE}${path}`, {
    ...options,
    headers,
    credentials: "include",
  });
  if (response.status === 204) return undefined as T;
  const contentType = response.headers.get("content-type") ?? "";
  const body = contentType.includes("application/json") ? await response.json() : await response.text();
  if (!response.ok) throw new ApiError(response.status, body);
  return body as T;
}

export async function ensureCsrf(): Promise<void> {
  await api("/api/auth/csrf/");
}

export function exportUrl(params: URLSearchParams): string {
  return `${API_BASE}/api/tickets/export/?${params.toString()}`;
}

function cookie(name: string): string | null {
  const match = document.cookie.split("; ").find((value) => value.startsWith(`${name}=`));
  return match ? decodeURIComponent(match.split("=")[1] ?? "") : null;
}

function readError(value: unknown): string {
  if (typeof value === "string") return value || "Request failed";
  if (!value || typeof value !== "object") return "Request failed";
  const record = value as Record<string, unknown>;
  const error = record.error as Record<string, unknown> | undefined;
  const details = error?.details ?? record;
  return flatten(details)[0] ?? "Request failed";
}

function flatten(value: unknown): string[] {
  if (typeof value === "string") return [value];
  if (Array.isArray(value)) return value.flatMap(flatten);
  if (value && typeof value === "object") return Object.values(value).flatMap(flatten);
  return [];
}

