import type { ContactInPayload, OkOut } from "@/lib/types";

import { request } from "./client";

/**
 * Sends a message from the public contact form to the site contact address.
 *
 * @param payload - Sender name, reply email address, and message text.
 * @returns An acknowledgement once the message is accepted for delivery.
 * @throws ApiError with status 422 for invalid input, 429 when rate limited, or 503 when delivery fails.
 */
export function sendContactMessage(payload: ContactInPayload): Promise<OkOut> {
  return request<OkOut>("/api/contact", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}
