import { z } from "zod";

import { type Translate } from "@/lib/validation/common";

/** Simple email shape check. The backend performs the authoritative validation. */
const EMAIL_RE = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;

/**
 * Builds the contact form schema.
 *
 * @param t - Translation function for the `contact.errors` namespace.
 * @returns A zod schema validating `name`, `email`, and `message`.
 */
export function buildContactSchema(t: Translate) {
  return z.object({
    name: z.string().trim().min(1, t("required")).max(80, t("nameTooLong")),
    email: z
      .string()
      .trim()
      .min(1, t("required"))
      .regex(EMAIL_RE, t("invalidEmail")),
    message: z.string().trim().min(1, t("required")).max(5000, t("messageTooLong")),
  });
}

export type ContactFormValues = z.infer<ReturnType<typeof buildContactSchema>>;
