import { getTranslations } from "next-intl/server";

import AppForm from "@/components/forms/AppForm";
import { Link } from "@/i18n/navigation";
import { getCategories, getMyApps } from "@/lib/api";
import {
  getCurrentUser,
  redirectToSignIn,
  sessionRequestInit,
} from "@/lib/auth/server";
import { MAX_OWNED_APPS } from "@/lib/constants";

/**
 * Form for a member to add an app they built. Shows a message instead of the form when the
 * email is not verified within the 24-hour window, or when a non-admin owns the maximum number of apps.
 *
 * Input: `locale` route parameter. Output: the create form, a blocking message, or a redirect to sign in.
 */
export default async function NewMyAppPage({
  params,
}: {
  params: Promise<{ locale: string }>;
}) {
  const { locale } = await params;
  const user = await getCurrentUser();
  if (!user) redirectToSignIn(locale, "/my-apps/new");

  const init = await sessionRequestInit();
  const [categories, owned, t] = await Promise.all([
    getCategories(locale).catch(() => []),
    getMyApps(locale, init).catch(() => []),
    getTranslations("myApps"),
  ]);

  const needsVerification = !user.can_create_apps;
  const atLimit = !user.is_admin && owned.length >= MAX_OWNED_APPS;
  if (needsVerification || atLimit) {
    return (
      <div className="mx-auto max-w-xl space-y-4 pb-10 pt-16 text-center">
        <h1 className="text-2xl font-bold text-gray-900">
          {needsVerification ? t("verifyTitle") : t("limitTitle")}
        </h1>
        <p className="text-sm text-gray-600">
          {needsVerification
            ? t("verifyRequired")
            : t("limitReached", { max: MAX_OWNED_APPS })}
        </p>
        <Link href="/my-apps" className="text-sm font-medium text-gray-700 hover:underline">
          {t("backToList")}
        </Link>
      </div>
    );
  }

  return (
    <div className="pb-10 pt-6">
      <AppForm variant="owner" categories={categories} />
    </div>
  );
}
