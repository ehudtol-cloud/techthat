// Request-scoped memoized reads for Server Components. Layout and page
// components render in the same request, so these avoid duplicate fetches.
// Do not import this module from Client Components.
import { cache } from "react";

import { getApp } from "./appApi";
import { getCategories } from "./categoryApi";

/**
 * Memoized category list for the current server render.
 *
 * @param locale - Locale code for the request.
 * @returns Same result as `getCategories`, shared within one request.
 * @throws ApiError when the request fails.
 */
export const getCategoriesCached = cache(getCategories);

/**
 * Memoized published-app lookup for the current server render.
 *
 * @param locale - Locale used for localized fields.
 * @param slug - Unique app slug.
 * @returns Same result as `getApp`, shared between metadata and page rendering.
 * @throws ApiError when the request fails.
 */
export const getAppCached = cache(getApp);
