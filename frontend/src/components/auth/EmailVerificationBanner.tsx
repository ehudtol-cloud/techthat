"use client";

import { useTranslations } from "next-intl";
import { useState } from "react";

import { useCurrentUser } from "@/components/auth/AuthProvider";
import { resendVerification } from "@/lib/api";

/**
 * Shows a dismissible notice to signed-in users whose email is not verified, with a resend action.
 *
 * Output: the banner, or nothing when there is no user, the email is verified, or the banner was dismissed.
 */
export default function EmailVerificationBanner() {
  const user = useCurrentUser();
  const t = useTranslations("auth.banner");
  const [dismissed, setDismissed] = useState(false);
  const [status, setStatus] = useState<"idle" | "sending" | "sent" | "failed">("idle");

  if (!user || user.email_verified || dismissed) return null;
  const email = user.email;

  async function handleResend() {
    setStatus("sending");
    try {
      await resendVerification(email);
      setStatus("sent");
    } catch {
      setStatus("failed");
    }
  }

  return (
    <div className="border-b border-amber-200 bg-amber-50 px-4 py-3 text-sm text-amber-900">
      <div className="mx-auto flex max-w-6xl flex-wrap items-center justify-between gap-3">
        <p>{t("message")}</p>
        <div className="flex items-center gap-3">
          {status === "sent" && <span>{t("sent")}</span>}
          {status === "failed" && <span className="text-red-700">{t("failed")}</span>}
          <button
            type="button"
            onClick={handleResend}
            disabled={status === "sending"}
            className="rounded-lg bg-amber-900 px-3 py-1.5 font-semibold text-white transition hover:bg-amber-800 disabled:opacity-60"
          >
            {t("resend")}
          </button>
          <button
            type="button"
            onClick={() => setDismissed(true)}
            className="font-medium underline hover:no-underline"
          >
            {t("dismiss")}
          </button>
        </div>
      </div>
    </div>
  );
}
