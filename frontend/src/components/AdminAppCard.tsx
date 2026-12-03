"use client";

import { useLocale, useTranslations } from "next-intl";
import { useRouter } from "next/navigation";
import { useState } from "react";

import { Link } from "@/i18n/navigation";
import { restoreApp } from "@/lib/api";
import type { AppCardOut } from "@/lib/types";

import AdminDeleteAppButton from "./AdminDeleteAppButton";
import AppCardBody from "./AppCardBody";
import AppStatusToggle from "./AppStatusToggle";

export default function AdminAppCard({ app }: { app: AppCardOut }) {
  const t = useTranslations("admin.apps");
  const tStatus = useTranslations("appStatus");
  const locale = useLocale();
  const router = useRouter();
  const [busy, setBusy] = useState(false);

  const isPendingDelete = app.status === "pending-delete";

  async function restore() {
    setBusy(true);
    try {
      await restoreApp(locale, app.slug);
      router.refresh();
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="w-40 shrink-0 rounded-2xl border border-gray-100 bg-white p-3 shadow-sm sm:w-44">
      <Link href={`/app/${app.slug}`} className="block">
        <AppCardBody app={app} />
      </Link>

      <p className="mt-2 text-xs font-medium text-gray-500">{tStatus(app.status)}</p>

      <div className="mt-3 flex items-center justify-between border-t border-gray-100 pt-2 text-xs">
        {isPendingDelete ? (
          <button
            type="button"
            onClick={restore}
            disabled={busy}
            className="font-medium text-green-600 hover:underline disabled:opacity-50"
          >
            {busy ? t("working") : t("restore")}
          </button>
        ) : (
          <AppStatusToggle app={app} />
        )}
        <div className="flex items-center gap-3">
          <Link
            href={`/admin/apps/${app.slug}/edit`}
            className="font-medium text-gray-700 hover:underline"
          >
            {t("edit")}
          </Link>
          <AdminDeleteAppButton slug={app.slug} />
        </div>
      </div>
    </div>
  );
}
