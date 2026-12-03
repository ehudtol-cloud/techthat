import { getTranslations } from "next-intl/server";

import AppCardBody from "@/components/AppCardBody";
import RemoveMyAppButton from "@/components/RemoveMyAppButton";
import { Link } from "@/i18n/navigation";
import { getMyApps } from "@/lib/api";
import {
  getCurrentUser,
  redirectToSignIn,
  sessionRequestInit,
} from "@/lib/auth/server";
import { MAX_OWNED_APPS } from "@/lib/constants";

/**
 * Lists the apps the signed-in user owns, in any status, with edit and remove actions.
 * Signed-out visitors are sent to sign in and returned here.
 *
 * Input: `locale` route parameter. Output: owned app list, or a redirect to sign in.
 */
export default async function MyAppsPage({
  params,
}: {
  params: Promise<{ locale: string }>;
}) {
  const { locale } = await params;
  const user = await getCurrentUser();
  if (!user) redirectToSignIn(locale, "/my-apps");

  const t = await getTranslations("myApps");
  const tStatus = await getTranslations("appStatus");
  const apps = await getMyApps(locale, await sessionRequestInit()).catch(
    () => [],
  );
  const needsVerification = !user.can_create_apps;
  const atLimit = !user.is_admin && apps.length >= MAX_OWNED_APPS;
  const canAdd = !needsVerification && !atLimit;

  return (
    <div className="space-y-6 pb-10 pt-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">{t("title")}</h1>
          <p className="mt-1 text-sm text-gray-500">{t("subtitle")}</p>
        </div>
        {canAdd && (
          <Link
            href="/my-apps/new"
            className="rounded-xl bg-gray-900 px-4 py-2 text-sm font-semibold text-white transition hover:bg-gray-700"
          >
            {t("addNew")}
          </Link>
        )}
      </div>

      {!user.is_admin && (
        <p className="text-sm text-gray-600">
          {t("countLabel", { count: apps.length, max: MAX_OWNED_APPS })}
        </p>
      )}

      {needsVerification && (
        <p className="rounded-xl bg-amber-50 p-3 text-sm text-amber-800">
          {t("verifyRequired")}
        </p>
      )}

      {atLimit && (
        <p className="rounded-xl bg-amber-50 p-3 text-sm text-amber-800">
          {t("limitReached", { max: MAX_OWNED_APPS })}
        </p>
      )}

      {apps.length === 0 ? (
        <p className="text-sm text-gray-500">{t("empty")}</p>
      ) : (
        <ul className="grid gap-3 sm:grid-cols-2">
          {apps.map((app) => (
            <li
              key={app.id}
              className="rounded-2xl border border-gray-100 bg-white p-3 shadow-sm"
            >
              <AppCardBody app={app} />
              <div className="mt-3 flex items-center justify-between border-t border-gray-100 pt-2 text-xs">
                <span className="text-gray-500">{tStatus(app.status)}</span>
                {app.status !== "pending-delete" && (
                  <div className="flex items-center gap-3">
                    <Link
                      href={`/my-apps/${app.slug}`}
                      className="font-medium text-gray-700 hover:underline"
                    >
                      {t("edit")}
                    </Link>
                    <RemoveMyAppButton slug={app.slug} />
                  </div>
                )}
              </div>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}
