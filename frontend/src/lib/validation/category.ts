import { z } from "zod";

import { SLUG_RE, type Translate } from "@/lib/validation/common";

export function buildCategorySchema(t: Translate) {
  return z.object({
    nameEn: z.string().min(1, t("errors.required")),
    nameHe: z.string().optional(),
    slug: z
      .string()
      .min(1, t("errors.required"))
      .regex(SLUG_RE, t("errors.invalidSlug")),
    icon: z.string(),
    order: z
      .number({ invalid_type_error: t("errors.invalidNumber") })
      .int(t("errors.invalidNumber"))
      .min(0, t("errors.invalidNumber")),
    parentId: z.string().optional(),
  });
}

export type CategoryFormValues = z.infer<ReturnType<typeof buildCategorySchema>>;
