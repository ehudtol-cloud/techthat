"use client";

import { zodResolver } from "@hookform/resolvers/zod";
import { useTranslations } from "next-intl";
import { useMemo } from "react";
import { useForm } from "react-hook-form";

import GoogleSignInButton from "@/components/auth/GoogleSignInButton";
import { errorCls, inputCls, labelCls, submitCls } from "@/components/forms/formPrimitives";
import { Link, useRouter } from "@/i18n/navigation";
import { ApiError, login } from "@/lib/api";
import { AUTH_FIELD_MAPPING, applyFormIssues, toFormIssues } from "@/lib/api/formErrors";
import { buildLoginSchema, type LoginFormValues } from "@/lib/validation/auth";

/**
 * Email and password sign-in. On success, navigates to `next` and refreshes server-rendered user state.
 *
 * Input: `next` - locale-less path to return to. `googleFailed` - true when the Google flow returned an error.
 * Output: the sign-in form. A 401 shows a generic credentials error.
 */
export default function LoginForm({
  next,
  googleFailed,
}: {
  next: string;
  googleFailed: boolean;
}) {
  const t = useTranslations("auth.login");
  const tFields = useTranslations("auth.fields");
  const tErr = useTranslations("auth.errors");
  const router = useRouter();

  const schema = useMemo(() => buildLoginSchema(tErr), [tErr]);

  const {
    register,
    handleSubmit,
    setError,
    formState: { errors, isSubmitting },
  } = useForm<LoginFormValues>({
    resolver: zodResolver(schema),
    defaultValues: { email: "", password: "" },
  });

  async function onSubmit(values: LoginFormValues) {
    try {
      await login(values);
      router.push(next);
      router.refresh();
    } catch (err) {
      if (err instanceof ApiError && err.status === 401) {
        setError("root", { message: tErr("invalidCredentials") });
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
    <form onSubmit={handleSubmit(onSubmit)} className="mx-auto max-w-sm space-y-5 pt-10">
      <h1 className="text-2xl font-bold text-gray-900">{t("title")}</h1>

      {googleFailed && <p className="text-sm text-red-600">{t("googleError")}</p>}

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

      <div className="space-y-1">
        <label htmlFor="password" className={labelCls}>
          {tFields("password")}
        </label>
        <input
          id="password"
          type="password"
          autoComplete="current-password"
          className={inputCls}
          {...register("password")}
        />
        {errors.password && <p className={errorCls}>{errors.password.message}</p>}
      </div>

      {errors.root && <p className="text-sm text-red-600">{errors.root.message}</p>}

      <button type="submit" disabled={isSubmitting} className={`${submitCls} w-full`}>
        {isSubmitting ? t("submitting") : t("submit")}
      </button>

      <div className="flex justify-end text-sm">
        <Link href="/forgot-password" className="font-medium text-gray-700 hover:underline">
          {t("forgot")}
        </Link>
      </div>

      <GoogleSignInButton next={next} />

      <p className="text-center text-sm text-gray-600">
        {t("noAccount")}{" "}
        <Link href="/register" className="font-semibold text-gray-900 hover:underline">
          {t("registerLink")}
        </Link>
      </p>
    </form>
  );
}
