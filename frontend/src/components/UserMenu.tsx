"use client";

import { useTranslations } from "next-intl";
import { useEffect, useRef, useState } from "react";

import { Link, usePathname, useRouter } from "@/i18n/navigation";
import { getPendingAppCount, logout } from "@/lib/api";
import type { UserOut } from "@/lib/types";

/**
 * Header control for a signed-in user: greeting whose name opens a menu (account, my apps, sign-out), plus admin link for admins.
 *
 * @param props.user - The signed-in user shown in the greeting and menu.
 */
export default function UserMenu({ user }: { user: UserOut }) {
  const t = useTranslations("header");
  const router = useRouter();
  const [open, setOpen] = useState(false);
  const [signingOut, setSigningOut] = useState(false);
  const [pendingCount, setPendingCount] = useState(0);
  const pathname = usePathname();
  const containerRef = useRef<HTMLDivElement>(null);

  // Closes the menu on outside click or Escape.
  useEffect(() => {
    if (!open) return;
    function handlePointerDown(e: MouseEvent) {
      if (!containerRef.current?.contains(e.target as Node)) setOpen(false);
    }
    function handleKeyDown(e: KeyboardEvent) {
      if (e.key === "Escape") setOpen(false);
    }
    document.addEventListener("mousedown", handlePointerDown);
    document.addEventListener("keydown", handleKeyDown);
    return () => {
      document.removeEventListener("mousedown", handlePointerDown);
      document.removeEventListener("keydown", handleKeyDown);
    };
  }, [open]);

  // Re-fetched on navigation so approvals made on admin pages update the badge.
  useEffect(() => {
    if (!user.is_admin) return;
    let active = true;
    getPendingAppCount()
      .then((res) => {
        if (active) setPendingCount(res.count);
      })
      .catch(() => {
        if (active) setPendingCount(0);
      });
    return () => {
      active = false;
    };
  }, [user.is_admin, pathname]);

  async function handleSignOut() {
    setSigningOut(true);
    try {
      await logout();
    } finally {
      setSigningOut(false);
      setOpen(false);
      router.push("/");
      router.refresh();
    }
  }

  return (
    <div ref={containerRef} className="relative flex min-w-0 items-center gap-3 text-sm">
      <span className="max-w-24 truncate text-gray-500 sm:max-w-32">
        {t.rich("greeting", {
          name: user.display_name,
          userName: (chunks) => (
            <button
              type="button"
              aria-expanded={open}
              aria-haspopup="menu"
              onClick={() => setOpen((o) => !o)}
              className="font-bold text-gray-900 underline underline-offset-2 hover:text-gray-700"
            >
              {chunks}
            </button>
          ),
        })}
      </span>
      {open && (
        <div className="absolute end-0 top-full z-20 mt-2 flex w-44 flex-col rounded-lg border border-gray-100 bg-white py-1 shadow-lg">
          <Link
            href="/account"
            onClick={() => setOpen(false)}
            className="px-4 py-2 text-gray-700 hover:bg-gray-50 hover:text-gray-900"
          >
            {t("account")}
          </Link>
          {!user.is_admin && (
            <Link
              href="/my-apps"
              onClick={() => setOpen(false)}
              className="px-4 py-2 text-gray-700 hover:bg-gray-50 hover:text-gray-900"
            >
              {t("myApps")}
            </Link>
          )}
          <button
            type="button"
            onClick={handleSignOut}
            disabled={signingOut}
            className="px-4 py-2 text-start text-gray-700 hover:bg-gray-50 hover:text-gray-900 disabled:opacity-50"
          >
            {t("signOut")}
          </button>
        </div>
      )}
      {user.is_admin && (
        <Link href="/admin" className="relative text-gray-700 hover:text-gray-900">
          {t("admin")}
          {pendingCount > 0 && (
            <span
              role="img"
              aria-label={t("pendingApps", { count: pendingCount })}
              className="absolute -top-2 -end-3 flex h-4 min-w-4 items-center justify-center rounded-full bg-red-500 px-1 text-[10px] font-semibold leading-none text-white"
            >
              {pendingCount}
            </span>
          )}
        </Link>
      )}
    </div>
  );
}
