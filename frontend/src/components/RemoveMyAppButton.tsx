"use client";

import { useLocale, useTranslations } from "next-intl";
import { useRouter } from "next/navigation";
import { useState } from "react";

import { deleteMyApp } from "@/lib/api";

/**
 * Button that asks for confirmation, then requests removal of an owned app and refreshes the list.
 * The app is not deleted: it moves to pending-delete until an admin restores or reviews it.
 *
 * Input: `slug` of the owned app.
 * Output: a button. On success the page is refreshed so the app shows its pending-delete state.
 */
export default function RemoveMyAppButton({ slug }: { slug: string }) {
  const t = useTranslations("myApps");
  const locale = useLocale();
  const router = useRouter();
  const [busy, setBusy] = useState(false);

  async function remove() {
    if (!window.confirm(t("removeConfirm"))) return;
    setBusy(true);
    try {
      await deleteMyApp(locale, slug);
      router.refresh();
    } finally {
      setBusy(false);
    }
  }

  return (
    <button
      type="button"
      onClick={remove}
      disabled={busy}
      className="font-medium text-red-600 hover:underline disabled:opacity-50"
    >
      {t("remove")}
    </button>
  );
}
