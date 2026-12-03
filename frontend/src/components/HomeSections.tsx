"use client";

import { useTranslations } from "next-intl";

import AppCard from "@/components/AppCard";
import AppRow from "@/components/AppRow";
import { useCurrentUser } from "@/components/auth/AuthProvider";
import { useSearch } from "@/components/SearchContext";
import type { AppCardOut, CategoryOut } from "@/lib/types";

export interface CategoryRow {
  category: CategoryOut;
  apps: AppCardOut[];
}

export default function HomeSections({
  featured,
  rows,
}: {
  featured: AppCardOut[];
  rows: CategoryRow[];
}) {
  const t = useTranslations("home");
  const { query } = useSearch();
  const isAdmin = useCurrentUser()?.is_admin ?? false;

  const q = query.trim().toLowerCase();
  const matches = (app: AppCardOut) =>
    !q ||
    app.name.toLowerCase().includes(q) ||
    app.tagline.toLowerCase().includes(q);

  const visibleFeatured = featured.filter(matches);
  const visibleRows = rows
    .map((row) => ({ ...row, apps: row.apps.filter(matches) }))
    .filter((row) => row.apps.length > 0);

  const isEmpty = visibleFeatured.length === 0 && visibleRows.length === 0;

  return (
    <div>
      {isEmpty && (
        <p className="mt-12 text-center text-sm text-gray-500">
          {t("noResults")}
        </p>
      )}
      {visibleFeatured.length > 0 && (
        <AppRow title={t("featured")}>
          {visibleFeatured.map((app) => (
            <AppCard key={app.slug} app={app} showAdminControls={isAdmin} />
          ))}
        </AppRow>
      )}
      {visibleRows.map((row) => (
        <AppRow key={row.category.id} title={row.category.name}>
          {row.apps.map((app) => (
            <AppCard key={app.slug} app={app} showAdminControls={isAdmin} />
          ))}
        </AppRow>
      ))}
    </div>
  );
}
