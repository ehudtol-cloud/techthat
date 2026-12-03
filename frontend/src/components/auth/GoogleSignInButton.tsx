"use client";

import { useLocale, useTranslations } from "next-intl";

import { googleLoginUrl } from "@/lib/api";

/**
 * Starts the Google sign-in flow with a full-page navigation, since the backend handles the OAuth redirects.
 *
 * Input: `next` - locale-less app path to return to after sign-in. Defaults to "/".
 * Output: a link styled as a button.
 */
export default function GoogleSignInButton({ next = "/" }: { next?: string }) {
  const locale = useLocale();
  const t = useTranslations("auth.login");

  return (
    <a
      href={googleLoginUrl(locale, next)}
      className="flex w-full items-center justify-center rounded-xl border border-gray-300 bg-white px-4 py-2.5 text-sm font-semibold text-gray-900 transition hover:bg-gray-50"
    >
      {t("google")}
    </a>
  );
}
