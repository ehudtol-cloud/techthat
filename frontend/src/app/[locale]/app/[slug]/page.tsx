import type { Metadata } from "next";
import { getTranslations } from "next-intl/server";
import { notFound } from "next/navigation";

import AdminDeleteAppButton from "@/components/AdminDeleteAppButton";
import AppStatusToggle from "@/components/AppStatusToggle";
import PlatformBadges from "@/components/PlatformBadges";
import ScreenshotGallery from "@/components/ScreenshotGallery";
import StoreButtons from "@/components/StoreButtons";
import { Link } from "@/i18n/navigation";
import { ApiError, getAdminApp } from "@/lib/api";
import { getAppCached } from "@/lib/api/serverCache";
import { getCurrentUser, sessionRequestInit } from "@/lib/auth/server";
import type { AppDetailOut } from "@/lib/types";

async function fetchApp(locale: string, slug: string): Promise<AppDetailOut> {
  try {
    return await getAppCached(locale, slug);
  } catch (err) {
    if (err instanceof ApiError && err.status === 404) {
      // Unpublished apps are visible only to admins (non-admins get 401/403 here).
      const adminApp = await getAdminApp(locale, slug, await sessionRequestInit()).catch(
        () => null,
      );
      if (adminApp) return adminApp;
      notFound();
    }
    throw err;
  }
}

export async function generateMetadata({
  params,
}: {
  params: Promise<{ locale: string; slug: string }>;
}): Promise<Metadata> {
  const { locale, slug } = await params;
  try {
    const app = await getAppCached(locale, slug);
    return {
      title: `${app.name} · TechThat`,
      description: app.tagline,
    };
  } catch {
    return { title: "TechThat" };
  }
}

function formatDate(iso: string, locale: string): string {
  return new Date(iso).toLocaleDateString(locale, {
    year: "numeric",
    month: "2-digit",
    day: "2-digit",
  });
}

export default async function AppDetailPage({
  params,
}: {
  params: Promise<{ locale: string; slug: string }>;
}) {
  const { locale, slug } = await params;
  const t = await getTranslations("appPage");
  const tAdmin = await getTranslations("admin.apps");
  const app = await fetchApp(locale, slug);
  const user = await getCurrentUser().catch(() => null);

  const vibeRows: { label: string; items: string[] }[] = [
    { label: t("vibeTools"), items: app.vibe.tools },
    { label: t("vibeModels"), items: app.vibe.models },
    { label: t("vibeStack"), items: app.vibe.stack },
    { label: t("vibeDb"), items: app.vibe.db },
  ].filter((row) => row.items.length > 0);

  const PRICING_KEYS = ["free", "freemium", "paid", "subscription"];
  const pricingLabel = PRICING_KEYS.includes(app.pricing.model)
    ? t(`pricingModel.${app.pricing.model}`)
    : app.pricing.model;

  return (
    <div className="pt-6">
      {/* Header */}
      <div className="flex items-start gap-4">
        <div className="flex w-24 shrink-0 flex-col items-center">
          <img
            src={app.logo.url}
            alt={app.logo.alt ?? app.name}
            className="h-24 w-24 rounded-3xl border border-gray-100 object-contain shadow-sm"
          />
          <div className="mt-2 whitespace-nowrap text-center text-[11px] leading-4 text-gray-500">
            <p>{t("createdAt", { date: formatDate(app.createdAt, locale) })}</p>
            <p>{t("updatedAt", { date: formatDate(app.updatedAt, locale) })}</p>
          </div>
        </div>
        <div className="min-w-0">
          <h1 className="text-2xl font-bold text-gray-900">{app.name}</h1>
          <p className="mt-1 text-sm text-gray-500">{app.tagline}</p>
          <div className="mt-2">
            <PlatformBadges platforms={app.platforms} />
          </div>
        </div>
      </div>

      {user?.is_admin && (
        <div className="mt-4 flex items-center gap-4 text-sm">
          <AppStatusToggle app={app} />
          <Link
            href={`/admin/apps/${app.slug}/edit`}
            className="font-medium text-gray-700 hover:underline"
          >
            {tAdmin("edit")}
          </Link>
          <AdminDeleteAppButton slug={app.slug} />
        </div>
      )}

      {/* Store buttons */}
      <div className="mt-6">
        <StoreButtons links={app.links} />
      </div>

      {/* Screenshots */}
      {app.screenshots.length > 0 && (
        <section className="mt-8">
          <h2 className="px-1 text-lg font-bold text-gray-900">
            {t("screenshots")}
          </h2>
          <div className="mt-3">
            <ScreenshotGallery screenshots={app.screenshots} name={app.name} />
          </div>
        </section>
      )}

      {/* About */}
      <section className="mt-8">
        <h2 className="px-1 text-lg font-bold text-gray-900">{t("about")}</h2>
        <p className="mt-2 whitespace-pre-line px-1 text-sm leading-6 text-gray-700">
          {app.description}
        </p>
      </section>

      {/* Categories + tags */}
      {(app.categories.length > 0 || app.tags.length > 0) && (
        <section className="mt-8 space-y-3">
          {app.categories.length > 0 && (
            <div>
              <h3 className="px-1 text-sm font-semibold text-gray-900">
                {t("categories")}
              </h3>
              <div className="mt-2 flex flex-wrap gap-2">
                {app.categories.map((cat) => (
                  <Link
                    key={cat.id}
                    href={`/category/${cat.slug}`}
                    className="rounded-full border border-gray-200 bg-white px-3 py-1 text-xs font-medium text-gray-700 transition hover:bg-gray-50"
                  >
                    {cat.icon && <span className="me-1">{cat.icon}</span>}
                    {cat.name}
                  </Link>
                ))}
              </div>
            </div>
          )}
          {app.tags.length > 0 && (
            <div>
              <h3 className="px-1 text-sm font-semibold text-gray-900">
                {t("tags")}
              </h3>
              <div className="mt-2 flex flex-wrap gap-2">
                {app.tags.map((tag) => (
                  <span
                    key={tag}
                    className="rounded-full bg-gray-100 px-3 py-1 text-xs text-gray-600"
                  >
                    #{tag}
                  </span>
                ))}
              </div>
            </div>
          )}
        </section>
      )}

      {/* Vibe coding */}
      {(vibeRows.length > 0 || app.vibe.buildTimeHours != null) && (
        <section className="mt-8 rounded-2xl border border-gray-100 bg-gray-50 p-4">
          <h2 className="text-lg font-bold text-gray-900">{t("vibe")}</h2>
          <dl className="mt-3 space-y-3">
            {vibeRows.map((row) => (
              <div key={row.label}>
                <dt className="text-xs font-semibold uppercase tracking-wide text-gray-500">
                  {row.label}
                </dt>
                <dd className="mt-1 flex flex-wrap gap-1.5">
                  {row.items.map((item) => (
                    <span
                      key={item}
                      className="rounded-lg bg-white px-2.5 py-1 text-xs font-medium text-gray-700 shadow-sm"
                    >
                      {item}
                    </span>
                  ))}
                </dd>
              </div>
            ))}
            {app.vibe.buildTimeHours != null && (
              <div className="text-sm font-medium text-gray-700">
                {t("buildTime", { hours: app.vibe.buildTimeHours })}
              </div>
            )}
          </dl>
        </section>
      )}

      {/* Pricing */}
      <section className="mt-8">
        <h2 className="px-1 text-lg font-bold text-gray-900">
          {t("pricing")}
        </h2>
        <p className="mt-2 px-1 text-sm text-gray-700">
          <span className="rounded-lg bg-gray-100 px-2.5 py-1 font-medium">
            {pricingLabel}
          </span>
          {app.pricing.priceText && (
            <span className="ms-2 text-gray-500">{app.pricing.priceText}</span>
          )}
        </p>
      </section>
    </div>
  );
}
