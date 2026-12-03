import en from "@/content/privacy-policy.en.json";
import he from "@/content/privacy-policy.he.json";

export interface PrivacyPolicySection {
  heading: string;
  paragraphs: string[];
}

/** Privacy policy text for one locale. Stored in `src/content/privacy-policy.<locale>.json`. */
export interface PrivacyPolicy {
  title: string;
  lastUpdated: string;
  intro: string;
  sections: PrivacyPolicySection[];
}

const POLICIES: Record<string, PrivacyPolicy> = { en, he };

/**
 * Returns the privacy policy text for a locale.
 *
 * @param locale - UI locale code ("en" or "he").
 * @returns The policy for that locale, or the English policy when none exists.
 */
export function getPrivacyPolicy(locale: string): PrivacyPolicy {
  return POLICIES[locale] ?? en;
}
