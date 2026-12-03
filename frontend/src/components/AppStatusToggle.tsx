"use client";

import { useLocale, useTranslations } from "next-intl";
import { useRouter } from "next/navigation";
import { useState } from "react";

import { setAppStatus } from "@/lib/api";
import type { AppCardOut } from "@/lib/types";

/**
 * Admin button that publishes a non-published app, or unlists a published one, then refreshes the page.
 *
 * @param app - App whose status is toggled.
 */
export default function AppStatusToggle({
  app,
}: {
  app: Pick<AppCardOut, "slug" | "status">;
}) {
  const t = useTranslations("admin.apps");
  const locale = useLocale();
  const router = useRouter();
  const [busy, setBusy] = useState(false);

  const isEnabled = app.status === "published";

  async function toggleStatus() {
    setBusy(true);
    try {
      await setAppStatus(locale, app.slug, isEnabled ? "unlisted" : "published");
      router.refresh();
    } finally {
      setBusy(false);
    }
  }

  return (
    <button
      type="button"
      onClick={toggleStatus}
      disabled={busy}
      className={`font-medium disabled:opacity-50 ${
        isEnabled ? "text-amber-600 hover:underline" : "text-green-600 hover:underline"
      }`}
    >
      {busy ? t("working") : isEnabled ? t("disable") : t("enable")}
    </button>
  );
}
