/**
 * Backend base URL. The browser uses same-origin paths, which Next.js rewrites to the backend
 * (see next.config.ts). Server code calls the backend directly using the server-only API_BASE_URL.
 */
export const BASE_URL =
  typeof window === "undefined"
    ? (process.env.API_BASE_URL ?? "http://localhost:8000")
    : "";

/** Error thrown for non-2xx API responses; carries the HTTP status and parsed body. */
export class ApiError extends Error {
  constructor(
    public status: number,
    message: string,
    public body?: unknown,
  ) {
    super(message);
    this.name = "ApiError";
  }
}

/** Single in-flight session refresh, shared by concurrent browser requests. */
let refreshInFlight: Promise<boolean> | null = null;

/**
 * Sends one HTTP request with the shared headers applied.
 *
 * String bodies are sent as JSON. FormData bodies are left for the browser to mark as multipart.
 * Non-GET requests send `X-Requested-With`, which the backend CSRF guard requires.
 *
 * @param path - Path beginning with `/api/...`, including any query string.
 * @param init - Optional fetch options. On the server, pass `headers.cookie` to forward the session.
 * @returns The raw fetch response.
 */
function send(path: string, init?: RequestInit): Promise<Response> {
  const method = (init?.method ?? "GET").toUpperCase();
  const headers = new Headers(init?.headers);
  if (typeof init?.body === "string" && !headers.has("Content-Type")) {
    headers.set("Content-Type", "application/json");
  }
  if (method !== "GET" && method !== "HEAD") {
    headers.set("X-Requested-With", "fetch");
  }
  return fetch(`${BASE_URL}${path}`, { cache: "no-store", ...init, headers });
}

/**
 * Asks the backend to rotate the session cookies. Concurrent callers share one request.
 *
 * @returns True when the refresh succeeded and the browser stored the new cookies.
 */
function refreshSessionOnce(): Promise<boolean> {
  refreshInFlight ??= send("/api/auth/refresh", { method: "POST" })
    .then((res) => res.ok)
    .catch(() => false)
    .finally(() => {
      refreshInFlight = null;
    });
  return refreshInFlight;
}

/**
 * Shared JSON request helper used by every domain API module.
 *
 * In the browser, a 401 from a non-auth endpoint triggers one shared session refresh and a single retry.
 *
 * @param path - Path beginning with `/api/...`, including any query string.
 * @param init - Optional fetch options (method, body, headers).
 * @returns The parsed JSON response body typed as `T`, or `undefined` for 204 responses.
 * @throws ApiError when the response status is not OK. `message` is the server `detail` when it is a string.
 */
export async function request<T>(path: string, init?: RequestInit): Promise<T> {
  let res = await send(path, init);
  if (
    res.status === 401 &&
    typeof window !== "undefined" &&
    !path.startsWith("/api/auth/") &&
    (await refreshSessionOnce())
  ) {
    res = await send(path, init);
  }

  if (!res.ok) {
    let body: unknown;
    try {
      body = await res.json();
    } catch {
      body = undefined;
    }
    const detail =
      body && typeof body === "object" && "detail" in body
        ? (body as { detail: unknown }).detail
        : undefined;
    throw new ApiError(
      res.status,
      typeof detail === "string" ? detail : res.statusText,
      body,
    );
  }

  if (res.status === 204) {
    return undefined as T;
  }
  return res.json() as Promise<T>;
}
