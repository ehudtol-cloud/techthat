"use client";

import { zodResolver } from "@hookform/resolvers/zod";
import { useTranslations } from "next-intl";
import { useMemo, useState } from "react";
import { useForm } from "react-hook-form";

import { errorCls, inputCls, labelCls, submitCls, SuccessPanel } from "@/components/forms/formPrimitives";
import { Link } from "@/i18n/navigation";
import { ApiError, resetPassword } from "@/lib/api";
import { AUTH_FIELD_MAPPING, applyFormIssues, toFormIssues } from "@/lib/api/formErrors";
import { buildResetPasswordSchema, type ResetPasswordFormValues } from "@/lib/validation/auth";

/**
 * Sets a new password using the token from the reset email.
 *
 * Input: `token` - the query-string token, or null when it is missing.
 * Output: the reset form, a missing-token notice, or a success panel. A 400 means the token is invalid or expired.
 */
export default function ResetPasswordForm({ token }: { token: string | null }) {
  const t = useTranslations("auth.reset");
  const tLogin = useTranslations("auth.login");
  const tFields = useTranslations("auth.fields");
  const tErr = useTranslations("auth.errors");
  const [done, setDone] = useState(false);

  const schema = useMemo(() => buildResetPasswordSchema(tErr), [tErr]);

  const {
    register,
    handleSubmit,
    setError,
    formState: { errors, isSubmitting },
  } = useForm<ResetPasswordFormValues>({
    resolver: zodResolver(schema),
    defaultValues: { password: "", confirmPassword: "" },
  });

  async function onSubmit(values: ResetPasswordFormValues) {
    if (!token) return;
    try {
      await resetPassword(token, values.password);
      setDone(true);
    } catch (err) {
      if (err instanceof ApiError && err.status === 400) {
        setError("root", { message: tErr("tokenInvalid") });
        return;
      }
      applyFormIssues(
        toFormIssues(err, AUTH_FIELD_MAPPING, {
          slugTaken: tErr("emailTaken"),
          serverError: tErr("serverError"),
        }),
        setError,
      );
    }
  }

  if (!token) {
    return (
      <div className="mx-auto max-w-sm space-y-4 pt-10">
        <h1 className="text-2xl font-bold text-gray-900">{t("title")}</h1>
        <p className="text-sm text-red-600">{t("missingToken")}</p>
        <Link href="/forgot-password" className="font-medium text-gray-900 hover:underline">
          {t("requestNew")}
        </Link>
      </div>
    );
  }

  if (done) {
    return (
      <div className="mx-auto max-w-sm pt-10">
        <h1 className="mb-6 text-2xl font-bold text-gray-900">{t("title")}</h1>
        <SuccessPanel message={t("success")} href="/login" linkLabel={tLogin("submit")} />
      </div>
    );
  }

  return (
    <form onSubmit={handleSubmit(onSubmit)} className="mx-auto max-w-sm space-y-5 pt-10">
      <h1 className="text-2xl font-bold text-gray-900">{t("title")}</h1>

      <div className="space-y-1">
        <label htmlFor="password" className={labelCls}>
          {tFields("newPassword")}
        </label>
        <input
          id="password"
          type="password"
          autoComplete="new-password"
          className={inputCls}
          {...register("password")}
        />
        {errors.password && <p className={errorCls}>{errors.password.message}</p>}
      </div>

      <div className="space-y-1">
        <label htmlFor="confirmPassword" className={labelCls}>
          {tFields("confirmPassword")}
        </label>
        <input
          id="confirmPassword"
          type="password"
          autoComplete="new-password"
          className={inputCls}
          {...register("confirmPassword")}
        />
        {errors.confirmPassword && <p className={errorCls}>{errors.confirmPassword.message}</p>}
      </div>

      {errors.root && <p className="text-sm text-red-600">{errors.root.message}</p>}

      <button type="submit" disabled={isSubmitting} className={`${submitCls} w-full`}>
        {isSubmitting ? t("submitting") : t("submit")}
      </button>
    </form>
  );
}
