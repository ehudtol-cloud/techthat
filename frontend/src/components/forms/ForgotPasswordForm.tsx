"use client";

import { zodResolver } from "@hookform/resolvers/zod";
import { useTranslations } from "next-intl";
import { useMemo, useState } from "react";
import { useForm } from "react-hook-form";

import { errorCls, inputCls, labelCls, submitCls } from "@/components/forms/formPrimitives";
import { Link } from "@/i18n/navigation";
import { forgotPassword } from "@/lib/api";
import { AUTH_FIELD_MAPPING, applyFormIssues, toFormIssues } from "@/lib/api/formErrors";
import { buildForgotPasswordSchema, type ForgotPasswordFormValues } from "@/lib/validation/auth";

/**
 * Requests a password reset email. The response is the same whether or not the account exists.
 *
 * Output: the email form, replaced by a neutral confirmation message after submission.
 */
export default function ForgotPasswordForm() {
  const t = useTranslations("auth.forgot");
  const tLogin = useTranslations("auth.login");
  const tFields = useTranslations("auth.fields");
  const tErr = useTranslations("auth.errors");
  const [sent, setSent] = useState(false);

  const schema = useMemo(() => buildForgotPasswordSchema(tErr), [tErr]);

  const {
    register,
    handleSubmit,
    setError,
    formState: { errors, isSubmitting },
  } = useForm<ForgotPasswordFormValues>({
    resolver: zodResolver(schema),
    defaultValues: { email: "" },
  });

  async function onSubmit(values: ForgotPasswordFormValues) {
    try {
      await forgotPassword(values.email);
      setSent(true);
    } catch (err) {
      applyFormIssues(
        toFormIssues(err, AUTH_FIELD_MAPPING, {
          slugTaken: tErr("emailTaken"),
          serverError: tErr("serverError"),
        }),
        setError,
      );
    }
  }

  return (
    <div className="mx-auto max-w-sm space-y-5 pt-10">
      <h1 className="text-2xl font-bold text-gray-900">{t("title")}</h1>

      {sent ? (
        <p className="text-sm text-green-700">{t("sent")}</p>
      ) : (
        <form onSubmit={handleSubmit(onSubmit)} className="space-y-5">
          <p className="text-sm text-gray-600">{t("description")}</p>

          <div className="space-y-1">
            <label htmlFor="email" className={labelCls}>
              {tFields("email")}
            </label>
            <input
              id="email"
              type="email"
              autoComplete="email"
              className={inputCls}
              {...register("email")}
            />
            {errors.email && <p className={errorCls}>{errors.email.message}</p>}
          </div>

          {errors.root && <p className="text-sm text-red-600">{errors.root.message}</p>}

          <button type="submit" disabled={isSubmitting} className={`${submitCls} w-full`}>
            {isSubmitting ? t("submitting") : t("submit")}
          </button>
        </form>
      )}

      <p className="text-center text-sm">
        <Link href="/login" className="font-medium text-gray-700 hover:underline">
          {tLogin("submit")}
        </Link>
      </p>
    </div>
  );
}
