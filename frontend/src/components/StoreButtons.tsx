import { useTranslations } from "next-intl";

import type { StoreLink } from "@/lib/types";

export default function StoreButtons({ links }: { links: StoreLink[] }) {
  const t = useTranslations("appPage");

  const byPlatform = new Map(links.map((link) => [link.platform, link]));
  const buttons: { key: string; label: string; url: string }[] = [];

  const ios = byPlatform.get("ios");
  if (ios) buttons.push({ key: "ios", label: t("getItOnAppStore"), url: ios.url });
  const android = byPlatform.get("android");
  if (android)
    buttons.push({
      key: "android",
      label: t("getItOnGooglePlay"),
      url: android.url,
    });
  const web = byPlatform.get("web");
  if (web) buttons.push({ key: "web", label: t("openWebsite"), url: web.url });

  if (buttons.length === 0) return null;

  return (
    <div className="flex flex-wrap gap-3">
      {buttons.map((btn) => (
        <a
          key={btn.key}
          href={btn.url}
          target="_blank"
          rel="noopener noreferrer"
          className="rounded-xl bg-gray-900 px-5 py-2.5 text-sm font-semibold text-white shadow-sm transition hover:bg-gray-700"
        >
          {btn.label}
        </a>
      ))}
    </div>
  );
}
