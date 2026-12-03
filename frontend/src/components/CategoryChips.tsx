"use client";

import { useTranslations } from "next-intl";

import { Link, usePathname } from "@/i18n/navigation";
import type { CategoryOut } from "@/lib/types";

export default function CategoryChips({
  categories,
}: {
  categories: CategoryOut[];
}) {
  const t = useTranslations("nav");
  const pathname = usePathname(); // pathname without the locale prefix

  // Admin apps has its own status filter; auth pages have no category browsing.
  if (["/admin/apps", "/login", "/register"].includes(pathname)) return null;

  const chipBase =
    "shrink-0 rounded-full border px-4 py-1.5 text-sm font-medium transition";
  const chipActive = "border-gray-900 bg-gray-900 text-white";
  const chipIdle =
    "border-gray-200 bg-white text-gray-700 hover:border-gray-300 hover:bg-gray-50";

  return (
    <nav className="border-b border-gray-100">
      <div className="scrollbar-hide mx-auto flex max-w-6xl gap-2 overflow-x-auto px-4 py-3">
        <Link
          href="/"
          className={`${chipBase} ${pathname === "/" ? chipActive : chipIdle}`}
        >
          {t("forYou")}
        </Link>
        {categories.map((cat) => {
          const href = `/category/${cat.slug}`;
          const active = pathname === href;
          return (
            <Link
              key={cat.id}
              href={href}
              className={`${chipBase} ${active ? chipActive : chipIdle}`}
            >
              {cat.icon && <span className="me-1">{cat.icon}</span>}
              {cat.name}
            </Link>
          );
        })}
      </div>
    </nav>
  );
}
