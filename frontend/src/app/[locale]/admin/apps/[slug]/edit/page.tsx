import { notFound } from "next/navigation";

import AdminDeleteAppButton from "@/components/AdminDeleteAppButton";
import AppForm from "@/components/forms/AppForm";
import { getAdminApp, getCategories } from "@/lib/api";
import { sessionRequestInit } from "@/lib/auth/server";

export default async function EditAppPage({
  params,
}: {
  params: Promise<{ locale: string; slug: string }>;
}) {
  const { locale, slug } = await params;

  const [categories, app] = await Promise.all([
    getCategories(locale).catch(() => []),
    getAdminApp(locale, slug, await sessionRequestInit()).catch(() => null),
  ]);

  if (!app) notFound();

  return (
    <div className="pt-6">
      <AppForm categories={categories} initialApp={app} />
      <div className="mx-auto mt-10 max-w-2xl border-t border-gray-200 pt-6">
        <AdminDeleteAppButton slug={app.slug} />
      </div>
    </div>
  );
}
