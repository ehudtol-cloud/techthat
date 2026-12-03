import type { Screenshot } from "@/lib/types";

export default function ScreenshotGallery({
  screenshots,
  name,
}: {
  screenshots: Screenshot[];
  name: string;
}) {
  if (!screenshots.length) return null;

  const ordered = [...screenshots].sort(
    (a, b) => (a.order ?? 0) - (b.order ?? 0),
  );

  return (
    <div className="scrollbar-hide -mx-1 flex gap-3 overflow-x-auto px-1 pb-2">
      {ordered.map((shot, i) => (
        <img
          key={`${shot.url}-${i}`}
          src={shot.url}
          alt={shot.caption ?? name}
          title={shot.caption ?? undefined}
          className="h-64 w-auto shrink-0 rounded-2xl border border-gray-100 object-cover shadow-sm"
          loading="lazy"
        />
      ))}
    </div>
  );
}
