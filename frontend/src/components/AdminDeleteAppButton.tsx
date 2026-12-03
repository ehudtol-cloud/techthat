"use client";

import { useTranslations } from "next-intl";
import { useState } from "react";

import { useRouter } from "@/i18n/navigation";
import { deleteApp } from "@/lib/api";

/**
 * Admin button that asks for confirmation, permanently deletes an app, then returns to the app list.
 *
 * Input: `slug` of the app to delete.
 * Output: a button. On success the user is sent to the admin app list.
 */
export default function AdminDeleteAppButton({ slug }: { slug: string }) {
  const t = useTranslations("admin.apps");
  const router = useRouter();
  const [busy, setBusy] = useState(false);
  const [failed, setFailed] = useState(false);

  async function remove() {
    if (!window.confirm(t("deleteConfirm"))) return;
    setBusy(true);
    setFailed(false);
    try {
      await deleteApp(slug);
      router.push("/admin/apps");
      router.refresh();
    } catch {
      setFailed(true);
      setBusy(false);
    }
  }

  const label = busy ? t("working") : t("delete");

  return (
    <div className="space-y-2">
      <button
        type="button"
        onClick={remove}
        disabled={busy}
        aria-label={label}
        title={label}
        className="inline-flex text-red-600 hover:text-red-700 disabled:opacity-50"
      >
        <svg
          viewBox="0 0 24 24"
          fill="none"
          stroke="currentColor"
          strokeWidth={2}
          strokeLinecap="round"
          strokeLinejoin="round"
          className="h-4 w-4"
          aria-hidden="true"
        >
          <path d="M3 6h18" />
          <path d="M8 6V4h8v2" />
          <path d="M19 6l-1 14H6L5 6" />
          <path d="M10 11v6" />
          <path d="M14 11v6" />
        </svg>
      </button>
      {failed && <p className="text-sm text-red-600">{t("deleteFailed")}</p>}
    </div>
  );
}
