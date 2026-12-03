import type { AppCardOut } from "@/lib/types";

import PlatformBadges from "./PlatformBadges";

/**
 * Card content shared by the public `AppCard` and the admin `AdminAppCard`:
 * logo, name, tagline, optional primary category, and platform badges.
 *
 * @param app - App summary to render.
 * @param showCategory - Show the primary category line (public cards only).
 */
export default function AppCardBody({
  app,
  showCategory = false,
}: {
  app: AppCardOut;
  showCategory?: boolean;
}) {
  return (
    <>
      <img
        src={app.logo.url}
        alt={app.logo.alt ?? app.name}
        className="h-16 w-16 rounded-2xl object-contain"
        loading="lazy"
      />
      <h3 className="mt-2 truncate text-sm font-semibold text-gray-900">{app.name}</h3>
      <p className="mt-0.5 line-clamp-2 min-h-8 text-xs text-gray-500">{app.tagline}</p>
      {showCategory && app.primaryCategory && (
        <p className="mt-1 truncate text-[11px] text-gray-400">
          {app.primaryCategory.name}
        </p>
      )}
      <div className="mt-2">
        <PlatformBadges platforms={app.platforms} />
      </div>
    </>
  );
}
