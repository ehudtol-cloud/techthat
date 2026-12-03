"use client";

import { useTranslations } from "next-intl";
import { useEffect, useRef, useState } from "react";

import { Link } from "@/i18n/navigation";
import { verifyEmail } from "@/lib/api";

/**
 * Verifies the email token from the link in the verification email. Runs once per mount.
 *
 * Input: `token` - the query-string token, or null when it is missing.
 * Output: a status message with a link back to the home page.
 */
export default function VerifyEmailPanel({ token }: { token: string | null }) {
  const t = useTranslations("auth.verify");
  const [status, setStatus] = useState<"loading" | "success" | "error">(
    token ? "loading" : "error",
  );
  // Guards against the double effect run in React StrictMode. The token is single-use.
  const started = useRef(false);

  useEffect(() => {
    if (!token || started.current) return;
    started.current = true;
    verifyEmail(token)
      .then(() => setStatus("success"))
      .catch(() => setStatus("error"));
  }, [token]);

  return (
    <div className="mx-auto max-w-md space-y-4 pt-10 text-center">
      <h1 className="text-2xl font-bold text-gray-900">{t("title")}</h1>
      {status === "loading" && <p className="text-sm text-gray-600">{t("verifying")}</p>}
      {status === "success" && <p className="text-sm text-green-700">{t("success")}</p>}
      {status === "error" && <p className="text-sm text-red-600">{t("failed")}</p>}
      <Link
        href="/"
        className="inline-block rounded-xl bg-gray-900 px-4 py-2 text-sm font-semibold text-white transition hover:bg-gray-700"
      >
        {t("backHome")}
      </Link>
    </div>
  );
}
