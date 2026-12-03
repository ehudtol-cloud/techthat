"use client";

import { zodResolver } from "@hookform/resolvers/zod";
import { useTranslations } from "next-intl";
import { useMemo, useState } from "react";
import { useForm } from "react-hook-form";

import { errorCls, inputCls, labelCls, submitCls } from "@/components/forms/formPrimitives";
import { ApiError, changePassword } from "@/lib/api";
import { AUTH_FIELD_MAPPING, applyFormIssues, toFormIssues } from "@/lib/api/formErrors";
import { buildChangePasswordSchema, type ChangePasswordFormValues } from "@/lib/validation/auth";

/**
 * Changes the signed-in user's password. Other sessions are signed out by the backend on success.
 *
 * Output: the change-password form. A 400 means the current password is wrong or the account has no password set.
 */
export default function ChangePasswordForm() {
  const t = useTranslations("auth.account");
  const tFields = useTranslations("auth.fields");
  const tErr = useTranslations("auth.errors");
  const [saved, setSaved] = useState(false);

  const schema = useMemo(() => buildChangePasswordSchema(tErr), [tErr]);

  const {
    register,
    handleSubmit,
    reset,
    setError,
    formState: { errors, isSubmitting },
  } = useForm<ChangePasswordFormValues>({
    resolver: zodResolver(schema),
    defaultValues: { currentPassword: "", newPassword: "", confirmPassword: "" },
  });

  async function onSubmit(values: ChangePasswordFormValues) {
    setSaved(false);
    try {
      await changePassword(values.currentPassword, values.newPassword);
      reset();
      setSaved(true);
    } catch (err) {
      if (err instanceof ApiError && err.status === 400) {
        setError("root", { message: t("passwordFailed") });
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

  return (
    <form onSubmit={handleSubmit(onSubmit)} className="space-y-5">
      <h2 className="text-lg font-semibold text-gray-900">{t("passwordTitle")}</h2>

      <div className="space-y-1">
        <label htmlFor="currentPassword" className={labelCls}>
          {tFields("currentPassword")}
        </label>
        <input
          id="currentPassword"
          type="password"
          autoComplete="current-password"
          className={inputCls}
          {...register("currentPassword")}
        />
        {errors.currentPassword && <p className={errorCls}>{errors.currentPassword.message}</p>}
      </div>

      <div className="space-y-1">
        <label htmlFor="newPassword" className={labelCls}>
          {tFields("newPassword")}
        </label>
        <input
          id="newPassword"
          type="password"
          autoComplete="new-password"
          className={inputCls}
          {...register("newPassword")}
        />
        {errors.newPassword && <p className={errorCls}>{errors.newPassword.message}</p>}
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
      {saved && <p className="text-sm text-green-700">{t("passwordSaved")}</p>}

      <button type="submit" disabled={isSubmitting} className={submitCls}>
        {t("passwordSubmit")}
      </button>
    </form>
  );
}
