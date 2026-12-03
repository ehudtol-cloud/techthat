import type { CategoryInPayload, CategoryOut } from "../types";

import { request } from "./client";

/**
 * Lists all categories in the requested locale.
 *
 * @param locale - Locale code, for example "en" or "he".
 * @returns Categories with localized names, ordered by the backend.
 * @throws ApiError when the request fails.
 */
export function getCategories(locale: string): Promise<CategoryOut[]> {
  return request<CategoryOut[]>(`/api/categories?locale=${locale}`);
}

/**
 * Creates a category.
 *
 * @param locale - Locale used for the returned localized name.
 * @param payload - Slug, localized name map, icon, order, and optional parent.
 * @returns The created category.
 * @throws ApiError with status 409 when the slug already exists, or 422 on invalid input.
 */
export function createCategory(
  locale: string,
  payload: CategoryInPayload,
): Promise<CategoryOut> {
  return request<CategoryOut>(`/api/categories?locale=${locale}`, {
    method: "POST",
    body: JSON.stringify(payload),
  });
}
