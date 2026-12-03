import { getPrivacyPolicy } from "@/lib/privacyPolicy";

/** Privacy policy page. The text comes from the locale's content file. */
export default async function PrivacyPolicyPage({
  params,
}: {
  params: Promise<{ locale: string }>;
}) {
  const { locale } = await params;
  const policy = getPrivacyPolicy(locale);

  return (
    <article className="mx-auto max-w-2xl space-y-8 pt-10">
      <header className="space-y-2">
        <h1 className="text-2xl font-bold text-gray-900">{policy.title}</h1>
        <p className="text-sm text-gray-500">{policy.lastUpdated}</p>
        <p className="text-sm leading-7 text-gray-700">{policy.intro}</p>
      </header>

      {policy.sections.map((section) => (
        <section key={section.heading} className="space-y-2">
          <h2 className="text-lg font-semibold text-gray-900">{section.heading}</h2>
          {section.paragraphs.map((paragraph) => (
            <p key={paragraph} className="text-sm leading-7 text-gray-700">
              {paragraph}
            </p>
          ))}
        </section>
      ))}
    </article>
  );
}
