import HomeSections, { type CategoryRow } from "@/components/HomeSections";
import { getAdminApps, getApps, getCategories } from "@/lib/api";
import { getCurrentUser, sessionRequestInit } from "@/lib/auth/server";

export default async function HomePage({
  params,
}: {
  params: Promise<{ locale: string }>;
}) {
  const { locale } = await params;

  const user = await getCurrentUser().catch(() => null);
  // Admins also receive unpublished apps (unlisted, pending) so they can enable or edit them here.
  const appsRequest = user?.is_admin
    ? sessionRequestInit().then((init) => getAdminApps(locale, init))
    : getApps(locale);

  const [categories, apps] = await Promise.all([
    getCategories(locale).catch(() => []),
    appsRequest.catch(() => []),
  ]);

  // The card DTO does not expose `featured`, so the section falls back to
  // the newest apps (the list endpoint is sorted by -publishedAt).
  const featured = apps.slice(0, 6);

  // Group the single published-app list by category ID instead of one request per category.
  const rows: CategoryRow[] = categories
    .map((category) => ({
      category,
      apps: apps.filter((app) => app.categoryIds.includes(category.id)),
    }))
    .filter((row) => row.apps.length > 0);

  return <HomeSections featured={featured} rows={rows} />;
}
