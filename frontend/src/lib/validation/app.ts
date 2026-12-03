import { z } from "zod";

import { PLATFORM_HOSTS, PLATFORMS, PRICING_MODELS } from "@/lib/constants";
import { localeEnum, type Translate } from "@/lib/validation/common";

export function buildAppSchema(t: Translate) {
  const optionalUrl = z.union([
    z.literal(""),
    z.string().url(t("errors.invalidUrl")),
  ]);

  const linkSchema = z.object({
    platform: z.enum(PLATFORMS),
    url: optionalUrl,
  });

  const screenshotSchema = z.object({
    url: optionalUrl,
    caption: z.string().optional(),
  });

  const translationSchema = z.object({
    locale: localeEnum,
    name: z.string().min(1, t("errors.required")),
    tagline: z.string().min(1, t("errors.required")),
    description: z.string().min(1, t("errors.required")),
  });

  return z
    .object({
      mainLocale: localeEnum,
      name: z.string().min(1, t("errors.required")),
      tagline: z.string().min(1, t("errors.required")),
      description: z.string().min(1, t("errors.required")),
      translations: z.array(translationSchema),
      logoUrl: z.string().url(t("errors.invalidUrl")),
      screenshots: z.array(screenshotSchema),
      links: z.array(linkSchema),
      primaryCategoryId: z.string().min(1, t("errors.required")),
      additionalCategoryIds: z.array(z.string()),
      tagsInput: z.string().optional(),
      pricingModel: z.enum(PRICING_MODELS),
      priceText: z.string().optional(),
      vibeTools: z.string().optional(),
      vibeModels: z.string().optional(),
      vibeStack: z.string().optional(),
      buildTimeHours: z
        .number({ invalid_type_error: t("errors.invalidNumber") })
        .min(0, t("errors.invalidNumber"))
        .optional(),
    })
    .superRefine((values, ctx) => {
      values.links.forEach((link, i) => {
        if (!link.url) return;
        const expectedHost = PLATFORM_HOSTS[link.platform];
        if (!expectedHost) return;
        let host = "";
        try {
          host = new URL(link.url).hostname;
        } catch {
          return; // url() validation already reports invalid URLs
        }
        if (host !== expectedHost) {
          ctx.addIssue({
            code: z.ZodIssueCode.custom,
            path: ["links", i, "url"],
            message:
              link.platform === "ios"
                ? t("errors.iosHost")
                : t("errors.androidHost"),
          });
        }
      });

      const seen = new Set<string>();
      values.translations.forEach((tr, i) => {
        if (tr.locale === values.mainLocale) {
          ctx.addIssue({
            code: z.ZodIssueCode.custom,
            path: ["translations", i, "locale"],
            message: t("errors.duplicateLocale"),
          });
        } else if (seen.has(tr.locale)) {
          ctx.addIssue({
            code: z.ZodIssueCode.custom,
            path: ["translations", i, "locale"],
            message: t("errors.duplicateLocale"),
          });
        }
        seen.add(tr.locale);
      });
    });
}

export type AppFormValues = z.infer<ReturnType<typeof buildAppSchema>>;
