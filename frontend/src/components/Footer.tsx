import { useTranslations } from "next-intl";

import { Link } from "@/i18n/navigation";

/** Site footer with links to the contact and privacy policy pages. */
export default function Footer() {
  const t = useTranslations("footer");

  return (
    <footer className="border-t border-gray-200 bg-white">
      <div className="mx-auto flex max-w-6xl flex-col gap-3 px-4 py-6 text-sm text-gray-600 sm:flex-row sm:items-center sm:justify-between">
        <p>{t("copyright", { year: String(new Date().getFullYear()) })}</p>
        <nav className="flex gap-4">
          <Link href="/contact" className="hover:text-gray-900 hover:underline">
            {t("contact")}
          </Link>
          <Link href="/privacy-policy" className="hover:text-gray-900 hover:underline">
            {t("privacy")}
          </Link>
        </nav>
      </div>
    </footer>
  );
}
