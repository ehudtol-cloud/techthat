import { defineRouting } from "next-intl/routing";

/** Supported UI locales. Single source for routing and locale validation. */
export const LOCALES = ["en", "he"] as const;

export type Locale = (typeof LOCALES)[number];

export const routing = defineRouting({
  locales: LOCALES,
  defaultLocale: "en",
  localePrefix: "always",
  localeCookie: {
    name: "NEXT_LOCALE",
    maxAge: 60 * 60 * 24 * 365,
  },
});
