import { notFound } from "next/navigation";

import AppForm from "@/components/forms/AppForm";
import { getCategories, getMyApp } from "@/lib/api";
import {
  getCurrentUser,
  redirectToSignIn,
  sessionRequestInit,
} from "@/lib/auth/server";

/**
 * Edit form for an app the signed-in user owns. Apps owned by someone else return 404.
 *
 * Input: `locale` and `slug` route parameters. Output: the owner edit form, a 404, or a redirect to sign in.
 */
export default async function EditMyAppPage({
  params,
}: {
  params: Promise<{ locale: string; slug: string }>;
}) {
  const { locale, slug } = await params;
  const user = await getCurrentUser();
  if (!user) redirectToSignIn(locale, `/my-apps/${slug}`);

  const init = await sessionRequestInit();
  const [categories, app] = await Promise.all([
    getCategories(locale).catch(() => []),
    getMyApp(locale, slug, init).catch(() => null),
  ]);

  if (!app) notFound();

  return (
    <div className="pb-10 pt-6">
      <AppForm variant="owner" categories={categories} initialApp={app} />
    </div>
  );
}
