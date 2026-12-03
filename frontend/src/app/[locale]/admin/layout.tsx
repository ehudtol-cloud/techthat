import { getTranslations } from "next-intl/server";
import type { ReactNode } from "react";

import { Link } from "@/i18n/navigation";
import { getCurrentUser, redirectToSignIn } from "@/lib/auth/server";

/**
 * Guards every admin page.
 *
 * Signed-out visitors are sent through the session-refresh route, then to the login page if refresh fails.
 * Signed-in non-admins see a localized 403 notice. Admin-only API calls still enforce the same rule on the backend.
 *
 * Input: `locale` route parameter. Output: the admin page, or a redirect or 403 notice.
 */
export default async function AdminLayout({
  children,
  params,
}: {
  children: ReactNode;
  params: Promise<{ locale: string }>;
}) {
  const { locale } = await params;
  const user = await getCurrentUser();

  if (!user) redirectToSignIn(locale, "/admin");

  if (!user.is_admin) {
    const t = await getTranslations("forbidden");
    return (
      <div className="pt-16 text-center">
        <h1 className="text-2xl font-bold text-gray-900">{t("title")}</h1>
        <p className="mt-3 text-sm text-gray-600">{t("description")}</p>
        <Link
          href="/"
          className="mt-6 inline-block rounded-xl bg-gray-900 px-4 py-2 text-sm font-semibold text-white transition hover:bg-gray-700"
        >
          {t("backHome")}
        </Link>
      </div>
    );
  }

  return children;
}
