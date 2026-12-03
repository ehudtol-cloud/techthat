import { getTranslations } from "next-intl/server";

import { Link } from "@/i18n/navigation";

/** Admin dashboard entries. Titles and descriptions are message keys under `admin`. */
const SECTIONS = [
  { href: "/admin/categories/new", title: "addCategoryTitle", desc: "addCategoryDesc" },
  { href: "/admin/apps/new", title: "addAppTitle", desc: "addAppDesc" },
  { href: "/admin/apps", title: "manageAppsTitle", desc: "manageAppsDesc" },
] as const;

export default async function AdminPage() {
  const t = await getTranslations("admin");

  return (
    <div className="pt-6">
      <h1 className="text-2xl font-bold text-gray-900">{t("title")}</h1>
      <p className="mt-1 text-sm text-gray-500">{t("subtitle")}</p>

      <div className="mt-6 grid gap-4 sm:grid-cols-2">
        {SECTIONS.map((section) => (
          <Link
            key={section.href}
            href={section.href}
            className="rounded-2xl border border-gray-100 bg-white p-5 shadow-sm transition hover:shadow-md"
          >
            <h2 className="text-base font-semibold text-gray-900">
              {t(section.title)}
            </h2>
            <p className="mt-1 text-sm text-gray-500">{t(section.desc)}</p>
          </Link>
        ))}
      </div>
    </div>
  );
}
