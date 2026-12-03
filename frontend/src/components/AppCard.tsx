"use client";

import { useTranslations } from "next-intl";

import { Link } from "@/i18n/navigation";
import type { AppCardOut } from "@/lib/types";

import AppCardBody from "./AppCardBody";
import AppStatusToggle from "./AppStatusToggle";

/**
 * Public app card linking to the app page. With `showAdminControls`, adds the status toggle and edit link below the card.
 *
 * @param app - App summary to render.
 * @param showAdminControls - Show admin controls (pass only for admin viewers).
 */
export default function AppCard({
  app,
  showAdminControls = false,
}: {
  app: AppCardOut;
  showAdminControls?: boolean;
}) {
  const t = useTranslations("admin.apps");

  if (!showAdminControls) {
    return (
      <Link
        href={`/app/${app.slug}`}
        className="block w-40 shrink-0 rounded-2xl border border-gray-100 bg-white p-3 shadow-sm transition hover:shadow-md sm:w-44"
      >
        <AppCardBody app={app} showCategory />
      </Link>
    );
  }

  return (
    <div className="w-40 shrink-0 rounded-2xl border border-gray-100 bg-white p-3 shadow-sm sm:w-44">
      <Link href={`/app/${app.slug}`} className="block">
        <AppCardBody app={app} showCategory />
      </Link>
      <div className="mt-3 flex items-center justify-between border-t border-gray-100 pt-2 text-xs">
        <AppStatusToggle app={app} />
        <Link
          href={`/admin/apps/${app.slug}/edit`}
          className="font-medium text-gray-700 hover:underline"
        >
          {t("edit")}
        </Link>
      </div>
    </div>
  );
}
