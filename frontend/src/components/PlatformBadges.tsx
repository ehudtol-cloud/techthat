const PLATFORM_LABELS: Record<string, string> = {
  ios: "iOS",
  android: "Android",
  web: "Web",
};

export default function PlatformBadges({ platforms }: { platforms: string[] }) {
  if (!platforms.length) return null;
  return (
    <div className="flex flex-wrap gap-1">
      {platforms.map((platform) => (
        <span
          key={platform}
          className="rounded-md bg-gray-100 px-1.5 py-0.5 text-[10px] font-semibold uppercase tracking-wide text-gray-600"
        >
          {PLATFORM_LABELS[platform] ?? platform}
        </span>
      ))}
    </div>
  );
}
