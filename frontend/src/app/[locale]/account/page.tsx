import { redirectToSignIn, getCurrentUser } from "@/lib/auth/server";
import AccountForm from "@/components/forms/AccountForm";
import ChangePasswordForm from "@/components/forms/ChangePasswordForm";
import { getTranslations } from "next-intl/server";

/**
 * Account page for the signed-in user. Signed-out visitors are sent to sign in and returned here.
 *
 * Input: `locale` route parameter. Output: profile and password forms, or a redirect to sign in.
 */
export default async function AccountPage({
  params,
}: {
  params: Promise<{ locale: string }>;
}) {
  const { locale } = await params;
  const user = await getCurrentUser();
  if (!user) redirectToSignIn(locale, "/account");

  const t = await getTranslations("auth.account");

  return (
    <div className="mx-auto max-w-xl space-y-10 pb-10 pt-10">
      <h1 className="text-2xl font-bold text-gray-900">{t("title")}</h1>
      <AccountForm user={user} />
      <ChangePasswordForm />
    </div>
  );
}
