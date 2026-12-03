import type { Metadata } from "next";
import { Heebo } from "next/font/google";
import { notFound } from "next/navigation";
import { NextIntlClientProvider } from "next-intl";
import { getMessages } from "next-intl/server";

import CategoryBar from "@/components/CategoryBar";
import { AuthProvider } from "@/components/auth/AuthProvider";
import EmailVerificationBanner from "@/components/auth/EmailVerificationBanner";
import Footer from "@/components/Footer";
import Header from "@/components/Header";
import { SearchProvider } from "@/components/SearchContext";
import { routing } from "@/i18n/routing";
import { getCurrentUser } from "@/lib/auth/server";

import "../globals.css";

const heebo = Heebo({
  subsets: ["hebrew", "latin"],
  variable: "--font-heebo",
  display: "swap",
});

export const metadata: Metadata = {
  title: "TechThat",
  description: "A directory of vibe-coded apps.",
};

export default async function LocaleLayout({
  children,
  params,
}: {
  children: React.ReactNode;
  params: Promise<{ locale: string }>;
}) {
  const { locale } = await params;
  if (!(routing.locales as readonly string[]).includes(locale)) {
    notFound();
  }
  const messages = await getMessages();
  // Public pages must still render when the auth check fails, so errors fall back to a guest view.
  const user = await getCurrentUser().catch(() => null);
  const dir = locale === "he" ? "rtl" : "ltr";

  return (
    <html lang={locale} dir={dir} className={heebo.variable}>
      <body>
        <NextIntlClientProvider locale={locale} messages={messages}>
          <AuthProvider user={user}>
            <SearchProvider>
              <Header />
              <CategoryBar locale={locale} />
              <EmailVerificationBanner />
              <main className="mx-auto max-w-6xl px-4 pb-16">{children}</main>
              <Footer />
            </SearchProvider>
          </AuthProvider>
        </NextIntlClientProvider>
      </body>
    </html>
  );
}
