import { type NextRequest, NextResponse } from "next/server";

import { BASE_URL } from "@/lib/api/client";
import { isSafeNextPath } from "@/lib/auth/redirect";

/**
 * Refreshes the session cookies, then redirects the browser to a page.
 *
 * The refresh cookie is scoped to /api/auth, so the browser only sends it to this path or the backend.
 * Server layouts use this route to recover from an expired access cookie on page navigation.
 *
 * Input: query `next` (page to open after a successful refresh) and `failure` (page to open otherwise).
 * Both must be same-site relative paths. Unsafe or missing values fall back to "/".
 * Output: 303 redirect. On success, the backend's Set-Cookie headers are forwarded to the browser.
 * Errors: an unreachable or rejecting backend is treated as a failed refresh and redirects to `failure`.
 */
export async function GET(request: NextRequest): Promise<NextResponse> {
  const next = request.nextUrl.searchParams.get("next");
  const failure = request.nextUrl.searchParams.get("failure");
  const successPath = isSafeNextPath(next) ? next : "/";
  const failurePath = isSafeNextPath(failure) ? failure : "/";

  let backendRes: Response | null = null;
  try {
    backendRes = await fetch(`${BASE_URL}/api/auth/refresh`, {
      method: "POST",
      headers: {
        cookie: request.headers.get("cookie") ?? "",
        "X-Requested-With": "fetch",
      },
      cache: "no-store",
    });
  } catch {
    backendRes = null;
  }

  if (!backendRes?.ok) {
    return NextResponse.redirect(new URL(failurePath, request.url), 303);
  }

  const response = NextResponse.redirect(new URL(successPath, request.url), 303);
  for (const cookie of backendRes.headers.getSetCookie()) {
    response.headers.append("set-cookie", cookie);
  }
  return response;
}
