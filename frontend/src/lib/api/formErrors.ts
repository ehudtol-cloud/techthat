import type { FieldValues, Path, UseFormSetError } from "react-hook-form";

import { ApiError } from "./client";

/** A form field error derived from an API failure. `field` is the react-hook-form field name. */
export interface FieldIssue {
  field: string;
  message: string;
}

/** Path segments from a FastAPI validation `loc` array, e.g. ["links", 0, "url"]. */
export type ErrorLoc = (string | number)[];

/** Describes how a form maps server validation errors onto its fields. */
export interface FormErrorMapping {
  /** Maps a validation `loc` (without the leading "body") to a field name, or null when unmapped. */
  mapLoc: (loc: ErrorLoc) => string | null;
  /** Optional mapping for string 422 details. Returns a field name, or null when unmapped. */
  mapDetail?: (detail: string) => string | null;
}

/** Localized fallback messages used when no specific field matches. */
export interface FormErrorMessages {
  slugTaken: string;
  serverError: string;
}

/**
 * Converts a failed API call into form field issues.
 *
 * - 409 becomes a `slug` issue.
 * - 422 details are mapped through `mapping`. Unmapped items are dropped.
 * - Anything else, or a 422 with no mapped items, becomes a `root` issue.
 *
 * @param err - Error thrown by the API layer.
 * @param mapping - Field mapping for 422 details.
 * @param messages - Localized fallback messages.
 * @returns Issues to apply with react-hook-form `setError`. Never empty.
 */
export function toFormIssues(
  err: unknown,
  mapping: FormErrorMapping,
  messages: FormErrorMessages,
): FieldIssue[] {
  if (err instanceof ApiError) {
    if (err.status === 409) {
      return [{ field: "slug", message: messages.slugTaken }];
    }
    if (err.status === 422) {
      const issues = mapValidationDetail(err.body, mapping, messages.serverError);
      if (issues.length) return issues;
    }
  }
  return [{ field: "root", message: messages.serverError }];
}

function mapValidationDetail(
  body: unknown,
  mapping: FormErrorMapping,
  fallbackMessage: string,
): FieldIssue[] {
  const detail =
    body && typeof body === "object" && "detail" in body
      ? (body as { detail: unknown }).detail
      : undefined;

  if (typeof detail === "string") {
    const field = mapping.mapDetail?.(detail);
    return field ? [{ field, message: detail }] : [];
  }

  if (!Array.isArray(detail)) return [];

  const issues: FieldIssue[] = [];
  for (const item of detail as { loc?: ErrorLoc; msg?: string }[]) {
    const loc = (item?.loc ?? []).filter((part) => part !== "body");
    const field = mapping.mapLoc(loc);
    if (field) issues.push({ field, message: item.msg ?? fallbackMessage });
  }
  return issues;
}

/**
 * Maps snake_case API fields (e.g. `display_name`) to camelCase form fields (e.g. `displayName`).
 * Used by the auth and account forms.
 */
export const AUTH_FIELD_MAPPING: FormErrorMapping = {
  mapLoc: ([head]) =>
    typeof head === "string"
      ? head.replace(/_([a-z])/g, (_, c: string) => c.toUpperCase())
      : null,
};

/**
 * Applies issues to react-hook-form fields. The `root` issue sets the form-level error.
 *
 * @param issues - Issues returned by `toFormIssues`.
 * @param setError - The `setError` function from `useForm`.
 */
export function applyFormIssues<T extends FieldValues>(
  issues: FieldIssue[],
  setError: UseFormSetError<T>,
): void {
  for (const issue of issues) {
    setError(issue.field as Path<T>, { message: issue.message });
  }
}
