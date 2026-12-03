import createMiddleware from "next-intl/middleware";

import { routing } from "./i18n/routing";

// next-intl's middleware does everything the previous custom middleware did:
// - locale prefix in the URL (routing.locales, localePrefix: "always")
// - NEXT_LOCALE cookie persistence (routing.localeCookie)
// - Accept-Language detection: "he" stays Hebrew, anything else falls back
//   to defaultLocale "en" (locales are only ["en", "he"]).
// Crucially, it also stamps the negotiated locale onto the request so that
// getRequestConfig()/getMessages() resolve the matching messages file.
// Without this, requestLocale was undefined and every page got en.json.
export default createMiddleware(routing);

export const config = {
  // Match all paths except API routes, Next internals and static files.
  matcher: ["/((?!api|_next|_vercel|.*\\..*).*)"],
};
