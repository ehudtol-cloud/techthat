"use client";

import { zodResolver } from "@hookform/resolvers/zod";
import { useTranslations } from "next-intl";
import { useMemo, useState } from "react";
import { useForm } from "react-hook-form";

import GoogleSignInButton from "@/components/auth/GoogleSignInButton";
import { errorCls, inputCls, labelCls, submitCls, SuccessPanel } from "@/components/forms/formPrimitives";
import { Link } from "@/i18n/navigation";
import { ApiError, register } from "@/lib/api";
import { AUTH_FIELD_MAPPING, applyFormIssues, toFormIssues } from "@/lib/api/formErrors";
import { buildRegisterSchema, type RegisterFormValues } from "@/lib/validation/auth";

/**
 * Email and password registration. The account is not signed in; the user verifies the email first.
 *
 * Output: the registration form, or a success panel with a link to sign in. A 409 shows an "email taken" error on the email field.
 */
export default function RegisterForm() {
  const t = useTranslations("auth.register");
  const tLogin = useTranslations("auth.login");
  const tFields = useTranslations("auth.fields");
  const tErr = useTranslations("auth.errors");
  const [created, setCreated] = useState(false);

  const schema = useMemo(() => buildRegisterSchema(tErr), [tErr]);

  const {
    register: registerField,
    handleSubmit,
    setError,
    formState: { errors, isSubmitting },
  } = useForm<RegisterFormValues>({
    resolver: zodResolver(schema),
    defaultValues: { email: "", password: "" },
  });

  async function onSubmit(values: RegisterFormValues) {
    try {
      await register(values);
      setCreated(true);
    } catch (err) {
      if (err instanceof ApiError && err.status === 409) {
        setError("email", { message: tErr("emailTaken") });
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

  if (created) {
    return (
      <div className="mx-auto max-w-sm pt-10">
        <h1 className="mb-6 text-2xl font-bold text-gray-900">{t("title")}</h1>
        <SuccessPanel
          message={t("successMessage")}
          href="/login"
          linkLabel={t("goToSignIn")}
        />
      </div>
    );
  }

  return (
    <form onSubmit={handleSubmit(onSubmit)} className="mx-auto max-w-sm space-y-5 pt-10">
      <h1 className="text-2xl font-bold text-gray-900">{t("title")}</h1>

      <div className="space-y-1">
        <label htmlFor="email" className={labelCls}>
          {tFields("email")}
        </label>
        <input
          id="email"
          type="email"
          autoComplete="email"
          className={inputCls}
          {...registerField("email")}
        />
        {errors.email && <p className={errorCls}>{errors.email.message}</p>}
      </div>

      <div className="space-y-1">
        <label htmlFor="password" className={labelCls}>
          {tFields("password")}
        </label>
        <input
          id="password"
          type="password"
          autoComplete="new-password"
          className={inputCls}
          {...registerField("password")}
        />
        {errors.password && <p className={errorCls}>{errors.password.message}</p>}
      </div>

      {errors.root && <p className="text-sm text-red-600">{errors.root.message}</p>}

      <button type="submit" disabled={isSubmitting} className={`${submitCls} w-full`}>
        {isSubmitting ? t("submitting") : t("submit")}
      </button>

      <GoogleSignInButton />

      <p className="text-center text-sm text-gray-600">
        {t("haveAccount")}{" "}
        <Link href="/login" className="font-semibold text-gray-900 hover:underline">
          {tLogin("submit")}
        </Link>
      </p>
    </form>
  );
}
