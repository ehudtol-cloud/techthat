import { getTranslations } from "next-intl/server";

import AdminAppCard from "@/components/AdminAppCard";
import { Link } from "@/i18n/navigation";
import { getAdminApps } from "@/lib/api";
import { sessionRequestInit } from "@/lib/auth/server";
import { APP_STATUSES } from "@/lib/constants";
import type { AppStatus } from "@/lib/types";

/**
 * Admin list of all apps, with a status filter and a Restore action for apps pending removal.
 *
 * Input: `locale` route parameter and optional `status` search parameter (one of APP_STATUSES).
 * An unknown or missing status shows all apps.
 * Output: the filtered app list.
 */
export default async function AdminAppsPage({
  params,
  searchParams,
}: {
  params: Promise<{ locale: string }>;
  searchParams: Promise<{ status?: string }>;
}) {
  const { locale } = await params;
  const { status } = await searchParams;
  const t = await getTranslations("admin.apps");
  const tStatus = await getTranslations("appStatus");
  const apps = await getAdminApps(locale, await sessionRequestInit()).catch(() => []);

  const activeStatus: AppStatus | null =
    APP_STATUSES.find((s) => s === status) ?? null;
  const visible = activeStatus
    ? apps.filter((app) => app.status === activeStatus)
    : apps;

  return (
    <div className="pt-6">
      <div className="flex items-center justify-between">
        <h1 className="text-2xl font-bold text-gray-900">{t("title")}</h1>
        <Link
          href="/admin/apps/new"
          className="rounded-xl bg-gray-900 px-4 py-2 text-sm font-semibold text-white transition hover:bg-gray-700"
        >
          {t("addNew")}
        </Link>
      </div>

      <nav className="mt-6 flex flex-wrap gap-2" aria-label={t("filterLabel")}>
        {[null, ...APP_STATUSES].map((value) => (
          <Link
            key={value ?? "all"}
            href={
              value ? { pathname: "/admin/apps", query: { status: value } } : "/admin/apps"
            }
            className={`rounded-full border px-3 py-1 text-xs font-medium transition ${
              activeStatus === value
                ? "border-gray-900 bg-gray-900 text-white"
                : "border-gray-200 bg-white text-gray-700 hover:bg-gray-50"
            }`}
          >
            {value ? tStatus(value) : t("filterAll")}
          </Link>
        ))}
      </nav>

      {visible.length === 0 ? (
        <p className="mt-8 text-sm text-gray-500">{t("empty")}</p>
      ) : (
        <div className="mt-6 flex flex-wrap gap-3">
          {visible.map((app) => (
            <AdminAppCard key={app.id} app={app} />
          ))}
        </div>
      )}
    </div>
  );
}
