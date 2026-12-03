import type {
  AppCardOut,
  AppDetailOut,
  AppInPayload,
  AppOwnerUpdatePayload,
  AppStatus,
  AppUpdatePayload,
  PendingCountOut,
} from "../types";

import { request } from "./client";

/**
 * Lists published apps, optionally filtered.
 *
 * @param locale - Locale used for localized taglines and category names.
 * @param opts - Optional filters: `category` slug, free-text `q`, and `platform` (ios | android | web).
 * @returns Published app cards, newest first.
 * @throws ApiError when the request fails.
 */
export function getApps(
  locale: string,
  opts: { category?: string; q?: string; platform?: string } = {},
): Promise<AppCardOut[]> {
  const params = new URLSearchParams({ locale });
  if (opts.category) params.set("category", opts.category);
  if (opts.q) params.set("q", opts.q);
  if (opts.platform) params.set("platform", opts.platform);
  return request<AppCardOut[]>(`/api/apps?${params.toString()}`);
}

/**
 * Retrieves a single published app by slug.
 *
 * @param locale - Locale used for localized fields.
 * @param slug - Unique app slug.
 * @returns Full app details including links, screenshots, and categories.
 * @throws ApiError with status 404 when the app is missing or not published.
 */
export function getApp(locale: string, slug: string): Promise<AppDetailOut> {
  return request<AppDetailOut>(
    `/api/apps/${encodeURIComponent(slug)}?locale=${locale}`,
  );
}

/**
 * Creates an app.
 *
 * @param locale - Locale used for the returned localized fields.
 * @param payload - App fields, localized text maps, links, and category IDs.
 * @returns The created app with full details.
 * @throws ApiError with status 403 when the email is unverified and the 24-hour window has passed, 409 on slug conflict, 409 "App limit reached" for members at the 3-app limit, or 422 for unknown category IDs.
 */
export function createApp(
  locale: string,
  payload: AppInPayload,
): Promise<AppDetailOut> {
  return request<AppDetailOut>(`/api/apps?locale=${locale}`, {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

/**
 * Lists all apps regardless of status (admin view).
 *
 * @param locale - Locale used for localized taglines.
 * @param init - Optional fetch options. On the server, pass `headers.cookie` so the admin session is sent.
 * @returns App cards for every status, newest first.
 * @throws ApiError with status 401 or 403 when the session is not an admin session.
 */
export function getAdminApps(
  locale: string,
  init?: RequestInit,
): Promise<AppCardOut[]> {
  return request<AppCardOut[]>(
    `/api/apps/admin/all?locale=${locale}`,
    init,
  );
}

/**
 * Retrieves any app by slug regardless of status (admin view).
 *
 * @param locale - Locale used for localized fields.
 * @param slug - Unique app slug.
 * @param init - Optional fetch options. On the server, pass `headers.cookie` so the admin session is sent.
 * @returns Full app details for the given slug.
 * @throws ApiError with status 404 when the app does not exist, or 401/403 for a non-admin session.
 */
export function getAdminApp(
  locale: string,
  slug: string,
  init?: RequestInit,
): Promise<AppDetailOut> {
  return request<AppDetailOut>(
    `/api/apps/admin/${encodeURIComponent(slug)}?locale=${locale}`,
    init,
  );
}

/**
 * Counts apps awaiting admin review (pending-create, pending-update, or pending-delete).
 *
 * @returns The pending count, as `{ count }`.
 * @throws ApiError with status 401 or 403 when the session is not an admin session.
 */
export function getPendingAppCount(): Promise<PendingCountOut> {
  return request<PendingCountOut>("/api/apps/admin/pending-count");
}

/**
 * Partially updates an app. Only fields present in `payload` are changed.
 *
 * @param locale - Locale used for the returned localized fields.
 * @param slug - Slug of the app to update.
 * @param payload - Partial app fields to apply.
 * @returns The updated app with full details.
 * @throws ApiError with status 404 when the app is missing, or 422 on invalid input.
 */
export function updateApp(
  locale: string,
  slug: string,
  payload: AppUpdatePayload,
): Promise<AppDetailOut> {
  return request<AppDetailOut>(
    `/api/apps/${encodeURIComponent(slug)}?locale=${locale}`,
    { method: "PATCH", body: JSON.stringify(payload) },
  );
}

/**
 * Lists apps owned by the signed-in user, in any status.
 *
 * @param locale - Locale used for localized taglines and category names.
 * @param init - Optional fetch options. On the server, pass `headers.cookie` so the session is sent.
 * @returns App cards owned by the user, newest first.
 * @throws ApiError with status 401 when the user is not signed in.
 */
export function getMyApps(
  locale: string,
  init?: RequestInit,
): Promise<AppCardOut[]> {
  return request<AppCardOut[]>(`/api/apps/mine?locale=${locale}`, init);
}

/**
 * Retrieves one app owned by the signed-in user, in any status.
 *
 * @param locale - Locale used for localized fields.
 * @param slug - Unique app slug.
 * @param init - Optional fetch options. On the server, pass `headers.cookie` so the session is sent.
 * @returns Full app details.
 * @throws ApiError with status 404 when the app does not exist or is not owned by the user, or 401 when not signed in.
 */
export function getMyApp(
  locale: string,
  slug: string,
  init?: RequestInit,
): Promise<AppDetailOut> {
  return request<AppDetailOut>(
    `/api/apps/mine/${encodeURIComponent(slug)}?locale=${locale}`,
    init,
  );
}

/**
 * Partially updates an app owned by the signed-in user. Status and featured cannot be changed.
 *
 * @param locale - Locale used for the returned localized fields.
 * @param slug - Slug of the owned app to update.
 * @param payload - Partial content fields to apply.
 * @returns The updated app with full details.
 * @throws ApiError with status 404 when the app is not owned by the user, 422 on invalid input, or 401 when not signed in.
 */
export function updateMyApp(
  locale: string,
  slug: string,
  payload: AppOwnerUpdatePayload,
): Promise<AppDetailOut> {
  return request<AppDetailOut>(
    `/api/apps/mine/${encodeURIComponent(slug)}?locale=${locale}`,
    { method: "PATCH", body: JSON.stringify(payload) },
  );
}

/**
 * Changes an app's publication status.
 *
 * @param locale - Locale used for the returned localized fields.
 * @param slug - Slug of the app to update.
 * @param status - New status value.
 * @returns The updated app with full details.
 * @throws ApiError with status 404 when the app is missing, or 422 for an invalid status.
 */
export function setAppStatus(
  locale: string,
  slug: string,
  status: AppStatus,
): Promise<AppDetailOut> {
  return request<AppDetailOut>(
    `/api/apps/${encodeURIComponent(slug)}/status?status=${encodeURIComponent(status)}&locale=${locale}`,
    { method: "POST" },
  );
}

/**
 * Requests removal of an app owned by the signed-in user. The app is hidden and its status becomes
 * pending-delete until an admin restores it. The app is not deleted.
 *
 * @param locale - Locale used for the returned localized fields.
 * @param slug - Slug of the owned app to remove.
 * @returns The app with status pending-delete.
 * @throws ApiError with status 404 when the app is not owned by the user, 409 when it is already pending removal, or 401 when not signed in.
 */
export function deleteMyApp(locale: string, slug: string): Promise<AppDetailOut> {
  return request<AppDetailOut>(
    `/api/apps/mine/${encodeURIComponent(slug)}?locale=${locale}`,
    { method: "DELETE" },
  );
}

/**
 * Restores an app pending removal to the status it had before the removal request.
 *
 * @param locale - Locale used for the returned localized fields.
 * @param slug - Slug of the app to restore.
 * @returns The restored app with full details.
 * @throws ApiError with status 404 when the app is missing, 409 when it is not pending removal, or 401/403 for a non-admin session.
 */
export function restoreApp(locale: string, slug: string): Promise<AppDetailOut> {
  return request<AppDetailOut>(
    `/api/apps/${encodeURIComponent(slug)}/restore?locale=${locale}`,
    { method: "POST" },
  );
}

/**
 * Permanently deletes an app from the database (admin only). This cannot be undone.
 *
 * @param slug - Slug of the app to delete.
 * @returns Nothing on success.
 * @throws ApiError with status 404 when the app is missing, or 401/403 for a non-admin session.
 */
export function deleteApp(slug: string): Promise<void> {
  return request<void>(`/api/apps/${encodeURIComponent(slug)}`, {
    method: "DELETE",
  });
}
