import type { Locale } from "@/i18n/routing";
import type { AppStatus } from "@/lib/types";

/** Every app status, in the order shown by the admin status filter. Mirrors the backend `AppStatus` Literal. */
export const APP_STATUSES: readonly AppStatus[] = [
  "pending-create",
  "pending-update",
  "pending-delete",
  "published",
  "unlisted",
  "rejected",
  "dead_link",
];

/** App store platforms accepted by the backend `links` and `platforms` fields. */
export const PLATFORMS = ["ios", "android", "web"] as const;
export type Platform = (typeof PLATFORMS)[number];

/** Expected store host per platform. Mirrors the backend `PLATFORM_HOSTS` (backend is canonical). */
export const PLATFORM_HOSTS: Partial<Record<Platform, string>> = {
  ios: "apps.apple.com",
  android: "play.google.com",
};

/** Pricing models accepted by the backend `pricing.model` field. */
export const PRICING_MODELS = ["free", "freemium", "paid", "subscription"] as const;
export type PricingModel = (typeof PRICING_MODELS)[number];

/** Maximum number of apps a non-admin member may own. Mirrors the backend `MAX_OWNED_APPS`. */
export const MAX_OWNED_APPS = 3;

/** Display names for the supported UI locales. */
export const LOCALE_LABELS: Record<Locale, string> = {
  en: "English",
  he: "עברית",
};
