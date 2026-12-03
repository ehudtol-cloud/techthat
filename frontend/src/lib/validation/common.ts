import { z } from "zod";

import { LOCALES } from "@/i18n/routing";

/** Lowercase, hyphen-separated slug. Mirrors the backend slug rules. */
export const SLUG_RE = /^[a-z0-9]+(-[a-z0-9]+)*$/;

/** Translation function signature, compatible with next-intl `t`. */
export type Translate = (key: string) => string;

/** Schema for a supported UI locale code. */
export const localeEnum = z.enum(LOCALES);
