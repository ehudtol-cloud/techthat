import type { UserOut, UserUpdatePayload } from "@/lib/types";

import { request } from "./client";

/**
 * Updates the signed-in user's profile. Only fields present in `payload` are changed.
 *
 * @param payload - Display name, avatar URL, or preferred locale.
 * @returns The updated user.
 * @throws ApiError with status 401 when not signed in, or 422 for invalid values.
 */
export function updateMe(payload: UserUpdatePayload): Promise<UserOut> {
  return request<UserOut>("/api/users/me", {
    method: "PATCH",
    body: JSON.stringify(payload),
  });
}
