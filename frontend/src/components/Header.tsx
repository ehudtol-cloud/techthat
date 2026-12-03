"use client";

import { useTranslations } from "next-intl";

import { Link } from "@/i18n/navigation";
import LanguageSwitcher from "@/components/LanguageSwitcher";
import { useCurrentUser } from "@/components/auth/AuthProvider";
import UserMenu from "@/components/UserMenu";
import { useSearch } from "@/components/SearchContext";

export default function Header() {
  const t = useTranslations("header");
  const { query, setQuery } = useSearch();
  const user = useCurrentUser();

  return (
    <header className="sticky top-0 z-10 border-b border-gray-100 bg-white/90 backdrop-blur">
      <div className="mx-auto flex max-w-6xl items-center gap-3 px-4 py-3">
        <Link
          href="/"
          className="shrink-0 text-xl font-bold tracking-tight text-gray-900"
        >
          {t("siteName")}
        </Link>
        <div className="relative min-w-0 w-32 sm:w-64">
          <input
            type="search"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder={t("searchPlaceholder")}
            className="w-full rounded-full border border-gray-200 bg-gray-50 px-4 py-2 text-sm outline-none transition focus:border-gray-300 focus:bg-white focus:ring-2 focus:ring-gray-100"
          />
        </div>
        <div className="ms-auto flex min-w-0 items-center gap-3">
          {user ? (
            <UserMenu user={user} />
          ) : (
            <div className="flex items-center gap-3 text-sm">
              <Link href="/login" className="text-gray-700 hover:text-gray-900">
                {t("signIn")}
              </Link>
            </div>
          )}
          <LanguageSwitcher />
        </div>
      </div>
    </header>
  );
}
