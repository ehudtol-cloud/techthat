import { cookies } from "next/headers";
import { redirect } from "next/navigation";
import { cache } from "react";

import { getMe } from "@/lib/api/authApi";
import { ApiError } from "@/lib/api/client";
import type { UserOut } from "@/lib/types";

/**
 * Sends a signed-out visitor to sign in. Tries a silent session refresh first, then falls back to the login page.
 *
 * @param locale - Current locale, used to build the localized URLs.
 * @param path - Locale-less app path to return to after sign-in, e.g. "/admin".
 * @returns Never. Calls `redirect`, which throws.
 */
export function redirectToSignIn(locale: string, path: string): never {
  const next = `/${locale}${path}`;
  const failure = `/${locale}/login?next=${encodeURIComponent(path)}`;
  redirect(
    `/api/auth/session-refresh?next=${encodeURIComponent(next)}&failure=${encodeURIComponent(failure)}`,
  );
}

/**
 * Builds fetch options that forward the browser's cookies to the backend.
 * Use it with server-side admin reads, for example `getAdminApps(locale, await sessionRequestInit())`.
 *
 * @returns Fetch options with a `cookie` header containing every cookie the browser sent.
 */
export async function sessionRequestInit(): Promise<RequestInit> {
  const jar = await cookies();
  const cookieHeader = jar
    .getAll()
    .map((c) => `${c.name}=${c.value}`)
    .join("; ");
  return { headers: { cookie: cookieHeader } };
}

/**
 * Resolves the signed-in user for the current request. Cached per request so layouts share one backend call.
 *
 * @returns The signed-in user, or null when there is no valid access session.
 * @throws ApiError for failures other than 401 (for example, the backend is unreachable).
 */
export const getCurrentUser = cache(async (): Promise<UserOut | null> => {
  try {
    return await getMe(await sessionRequestInit());
  } catch (error) {
    if (error instanceof ApiError && error.status === 401) {
      return null;
    }
    throw error;
  }
});
