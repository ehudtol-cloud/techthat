/**
 * Checks that a redirect target is a same-site relative path, which prevents open redirects.
 *
 * @param value - Candidate path, usually from a `next` or `failure` query parameter.
 * @returns True when the value starts with a single "/" and has no backslash.
 */
export function isSafeNextPath(value: string | null | undefined): value is string {
  return (
    typeof value === "string" &&
    value.startsWith("/") &&
    !value.startsWith("//") &&
    !value.includes("\\")
  );
}
