"use client";

import { zodResolver } from "@hookform/resolvers/zod";
import { useTranslations } from "next-intl";
import { useMemo, useState } from "react";
import { useForm } from "react-hook-form";

import { errorCls, inputCls, labelCls, selectCls, submitCls } from "@/components/forms/formPrimitives";
import { useRouter } from "@/i18n/navigation";
import { updateMe } from "@/lib/api";
import { AUTH_FIELD_MAPPING, applyFormIssues, toFormIssues } from "@/lib/api/formErrors";
import { LOCALES } from "@/i18n/routing";
import type { UserOut } from "@/lib/types";
import { buildAccountSchema, type AccountFormValues } from "@/lib/validation/auth";

/**
 * Edits the signed-in user's profile: display name, avatar URL, and preferred language.
 *
 * Input: `user` - the current user, used for the initial values.
 * Output: the profile form. Saves through `updateMe` and refreshes server-rendered user state on success.
 */
export default function AccountForm({ user }: { user: UserOut }) {
  const t = useTranslations("auth.account");
  const tFields = useTranslations("auth.fields");
  const tErr = useTranslations("auth.errors");
  const tLang = useTranslations("languageSwitcher");
  const router = useRouter();
  const [saved, setSaved] = useState(false);

  const schema = useMemo(() => buildAccountSchema(tErr), [tErr]);

  const {
    register,
    handleSubmit,
    setError,
    formState: { errors, isSubmitting },
  } = useForm<AccountFormValues>({
    resolver: zodResolver(schema),
    defaultValues: {
      displayName: user.display_name,
      avatarUrl: user.avatar_url ?? "",
      preferredLocale: user.preferred_locale as AccountFormValues["preferredLocale"],
    },
  });

  async function onSubmit(values: AccountFormValues) {
    setSaved(false);
    try {
      await updateMe({
        display_name: values.displayName,
        avatar_url: values.avatarUrl || null,
        preferred_locale: values.preferredLocale,
      });
      setSaved(true);
      router.refresh();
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
    <form onSubmit={handleSubmit(onSubmit)} className="space-y-5">
      <h2 className="text-lg font-semibold text-gray-900">{t("profileTitle")}</h2>

      <p className="text-sm text-gray-600">
        {t("emailLabel")}: {user.email}{" "}
        <span className={user.email_verified ? "text-green-700" : "text-amber-700"}>
          ({user.email_verified ? t("verified") : t("notVerified")})
        </span>
      </p>

      <div className="space-y-1">
        <label htmlFor="displayName" className={labelCls}>
          {tFields("displayName")}
        </label>
        <input id="displayName" className={inputCls} {...register("displayName")} />
        {errors.displayName && <p className={errorCls}>{errors.displayName.message}</p>}
      </div>

      <div className="space-y-1">
        <label htmlFor="avatarUrl" className={labelCls}>
          {tFields("avatarUrl")}
        </label>
        <input id="avatarUrl" type="url" className={inputCls} {...register("avatarUrl")} />
        {errors.avatarUrl && <p className={errorCls}>{errors.avatarUrl.message}</p>}
      </div>

      <div className="space-y-1">
        <label htmlFor="preferredLocale" className={labelCls}>
          {tFields("preferredLocale")}
        </label>
        <select id="preferredLocale" className={selectCls} {...register("preferredLocale")}>
          {LOCALES.map((code) => (
            <option key={code} value={code}>
              {tLang(code)}
            </option>
          ))}
        </select>
        {errors.preferredLocale && <p className={errorCls}>{errors.preferredLocale.message}</p>}
      </div>

      {errors.root && <p className="text-sm text-red-600">{errors.root.message}</p>}
      {saved && <p className="text-sm text-green-700">{t("profileSaved")}</p>}

      <button type="submit" disabled={isSubmitting} className={submitCls}>
        {t("profileSave")}
      </button>
    </form>
  );
}
