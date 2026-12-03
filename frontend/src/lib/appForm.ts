import { LOCALES, type Locale } from "@/i18n/routing";
import { PRICING_MODELS, type Platform, type PricingModel } from "@/lib/constants";
import type {
  AppDetailOut,
  AppInPayload,
  AppOwnerUpdatePayload,
} from "@/lib/types";
import type { AppFormValues } from "@/lib/validation/app";

/** Locale used as the main locale for new apps. */
export const DEFAULT_MAIN_LOCALE: Locale = "he";

/** Translation block fields that are localized. */
type LocalizedField = "name" | "tagline" | "description";

/** Non-main locale block edited in the app form. */
export type TranslationBlock = {
  locale: Locale;
  name: string;
  tagline: string;
  description: string;
};

/** Splits a comma-separated input into trimmed, non-empty values. */
export function splitCsv(value?: string): string[] {
  return (value ?? "")
    .split(",")
    .map((item) => item.trim())
    .filter(Boolean);
}

/** True when the locale code is written right-to-left. */
export const isRtlLocale = (code: string) => /^(he|ar|fa|ur)/i.test(code.trim());

/** Builds a localized map: the main locale value plus one entry per filled translation block. */
export function localizedPayload(
  mainLocale: string,
  mainValue: string,
  translations: { locale: string; [key: string]: string }[],
  field: "name" | "tagline" | "description",
): Record<string, string> {
  const out: Record<string, string> = { [mainLocale]: mainValue.trim() };
  for (const tr of translations) {
    const value = tr[field]?.trim();
    if (tr.locale && value) out[tr.locale] = value;
  }
  return out;
}

/**
 * Splits a localized map into the main-locale value and fills the matching translation blocks.
 * Mutates the blocks in `translations`.
 */
export function splitLocalized(
  map: Record<string, string | undefined> | null | undefined,
  mainLocale: string,
  field: LocalizedField,
  translations: TranslationBlock[],
): string {
  const entries = Object.entries(map ?? {}).filter(
    ([, v]) => typeof v === "string" && v,
  ) as [string, string][];
  const main = entries.find(([k]) => k === mainLocale)?.[1] ?? entries[0]?.[1] ?? "";
  for (const [k, v] of entries) {
    if (k === mainLocale) continue;
    const block = translations.find((tr) => tr.locale === k);
    if (block) block[field] = v;
  }
  return main;
}

/** Builds the form's default values from an existing app (edit mode). */
export function defaultsFromApp(app: AppDetailOut): Partial<AppFormValues> {
  const mainLocale: Locale =
    LOCALES.find((l) => app.taglineLocalized?.[l]) ?? DEFAULT_MAIN_LOCALE;

  const translations: TranslationBlock[] = LOCALES.filter((l) => l !== mainLocale).map(
    (l) => ({ locale: l, name: "", tagline: "", description: "" }),
  );

  const name = splitLocalized(
    app.nameLocalized ?? { [mainLocale]: app.name },
    mainLocale,
    "name",
    translations,
  );
  const tagline = splitLocalized(app.taglineLocalized, mainLocale, "tagline", translations);
  const description = splitLocalized(
    app.descriptionLocalized,
    mainLocale,
    "description",
    translations,
  );
  // Drop translation blocks that ended up empty.
  const usedTranslations = translations.filter((tr) => tr.name || tr.tagline || tr.description);

  const otherCategoryIds = app.categories
    .map((c) => c.id)
    .filter((id) => id !== app.primaryCategory?.id);

  return {
    mainLocale,
    name,
    tagline,
    description,
    translations: usedTranslations,
    logoUrl: app.logo.url,
    screenshots: app.screenshots.length
      ? app.screenshots.map((s) => ({ url: s.url, caption: s.caption ?? "" }))
      : [{ url: "", caption: "" }],
    links: app.links.length
      ? app.links.map((l) => ({ platform: l.platform as Platform, url: l.url }))
      : [{ platform: "web", url: "" }],
    primaryCategoryId: app.primaryCategory?.id ?? "",
    additionalCategoryIds: otherCategoryIds,
    tagsInput: app.tags.join(", "),
    pricingModel: (app.pricing.model as PricingModel) ?? "free",
    priceText: app.pricing.priceText ?? "",
    vibeTools: app.vibe.tools.join(", "),
    vibeModels: app.vibe.models.join(", "),
    vibeStack: app.vibe.stack.join(", "),
    buildTimeHours: app.vibe.buildTimeHours ?? undefined,
  };
}

/** Generates a 24-hex-char app id (ObjectId-shaped) so uploads can be filed before the app is saved. */
export function createDraftAppId(): string {
  const bytes = new Uint8Array(12);
  crypto.getRandomValues(bytes);
  return Array.from(bytes, (b) => b.toString(16).padStart(2, "0")).join("");
}

/** Converts validated form values into the POST payload for creating an app. */
export function buildAppPayload(values: AppFormValues, appId: string): AppInPayload {
  const { mainLocale, translations } = values;
  return {
    id: appId,
    name: localizedPayload(mainLocale, values.name, translations, "name"),
    tagline: localizedPayload(mainLocale, values.tagline, translations, "tagline"),
    description: localizedPayload(mainLocale, values.description, translations, "description"),
    logo: { url: values.logoUrl.trim() },
    screenshots: values.screenshots
      .filter((shot) => shot.url)
      .map((shot, i) => ({
        url: shot.url,
        ...(shot.caption?.trim() ? { caption: shot.caption.trim() } : {}),
        order: i,
      })),
    links: values.links
      .filter((link) => link.url)
      .map((link) => ({ platform: link.platform, url: link.url, verified: false })),
    primaryCategoryId: values.primaryCategoryId,
    categoryIds: values.additionalCategoryIds,
    tags: splitCsv(values.tagsInput),
    vibe: {
      tools: splitCsv(values.vibeTools),
      models: splitCsv(values.vibeModels),
      db: [],
      stack: splitCsv(values.vibeStack),
      ...(values.buildTimeHours != null ? { buildTimeHours: values.buildTimeHours } : {}),
    },
    pricing: {
      model: values.pricingModel,
      ...(values.priceText?.trim() ? { priceText: values.priceText.trim() } : {}),
    },
    languages: [],
    featured: false,
    status: "published",
  };
}

/** Strips fields the update endpoint does not accept (id, slug, status, featured). */
export function toUpdatePayload(payload: AppInPayload): AppOwnerUpdatePayload {
  const { id: _id, status: _s, featured: _f, ...rest } = payload;
  return rest;
}
