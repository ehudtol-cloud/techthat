import { getTranslations } from "next-intl/server";
import { notFound } from "next/navigation";

import AppCard from "@/components/AppCard";
import { getApps } from "@/lib/api";
import { getCategoriesCached } from "@/lib/api/serverCache";

export default async function CategoryPage({
  params,
}: {
  params: Promise<{ locale: string; slug: string }>;
}) {
  const { locale, slug } = await params;
  const t = await getTranslations("categoryPage");

  const categories = await getCategoriesCached(locale).catch(() => []);
  const category = categories.find((cat) => cat.slug === slug);
  if (!category) {
    notFound();
  }

  const apps = await getApps(locale, { category: slug }).catch(() => []);

  return (
    <div className="pt-6">
      <h1 className="text-2xl font-bold text-gray-900">
        {category.icon && <span className="me-2">{category.icon}</span>}
        {category.name}
      </h1>

      {apps.length === 0 ? (
        <p className="mt-12 text-center text-sm text-gray-500">{t("empty")}</p>
      ) : (
        <div className="mt-6 grid grid-cols-2 gap-4 sm:grid-cols-3 lg:grid-cols-4">
          {apps.map((app) => (
            <AppCard key={app.slug} app={app} />
          ))}
        </div>
      )}
    </div>
  );
}
