"use client";

import { zodResolver } from "@hookform/resolvers/zod";
import { useLocale, useTranslations } from "next-intl";
import { useEffect, useMemo, useState } from "react";
import { useForm } from "react-hook-form";

import {
  LinksField,
  ScreenshotsField,
  TranslationsField,
} from "@/components/forms/AppFormLists";
import { ImageUploadButton } from "@/components/forms/ImageUploadButton";
import {
  errorCls,
  inputCls,
  labelCls,
  sectionCls,
  submitCls,
  SuccessPanel,
} from "@/components/forms/formPrimitives";
import { LOCALES } from "@/i18n/routing";
import { createApp, updateApp, updateMyApp } from "@/lib/api";
import { toFormIssues, type FormErrorMapping } from "@/lib/api/formErrors";
import {
  buildAppPayload,
  createDraftAppId,
  DEFAULT_MAIN_LOCALE,
  defaultsFromApp,
  isRtlLocale,
  toUpdatePayload,
} from "@/lib/appForm";
import { LOCALE_LABELS } from "@/lib/constants";
import type { AppDetailOut, CategoryOut } from "@/lib/types";
import { buildAppSchema, type AppFormValues } from "@/lib/validation/app";

/** Maps FastAPI 422 locations for app payloads onto AppForm field names. */
const APP_ERROR_MAPPING: FormErrorMapping = {
  mapLoc: ([head, index, part]) => {
    if (
      head === "name" ||
      head === "tagline" ||
      head === "description" ||
      head === "primaryCategoryId"
    ) {
      return head;
    }
    if (head === "logo") return "logoUrl";
    if (head === "categoryIds") return "additionalCategoryIds";
    if (head === "links" && typeof index === "number") {
      return `links.${index}.${part === "platform" ? "platform" : "url"}`;
    }
    if (head === "screenshots" && typeof index === "number") {
      return `screenshots.${index}.url`;
    }
    return null;
  },
  mapDetail: (detail) => {
    // String details, e.g. "primaryCategoryId does not exist".
    if (detail.includes("primaryCategoryId")) return "primaryCategoryId";
    if (detail.includes("links[")) return "links";
    return null;
  },
};

/**
 * Shared app form. `variant="admin"` publishes and edits any app; `variant="owner"` is used by members
 * on the my-apps pages, where edits go through the owner endpoint and success returns to the list.
 *
 * Input: `categories` for the selectors, optional `initialApp` to edit. Output: the form, or a success panel.
 */
export default function AppForm({
  categories,
  initialApp,
  variant = "admin",
}: {
  categories: CategoryOut[];
  initialApp?: AppDetailOut;
  variant?: "admin" | "owner";
}) {
  const isEdit = !!initialApp;
  const isOwner = variant === "owner";
  const t = useTranslations("admin.form");
  const tAdmin = useTranslations("admin");
  const tMine = useTranslations("myApps");
  const locale = useLocale();

  // Rebuild the schema when the UI locale changes so zodResolver never caches
  // a stale compiled schema (which would validate against the previous locale).
  const schema = useMemo(() => buildAppSchema(t), [t, locale]);
  const [createdSlug, setCreatedSlug] = useState<string | null>(null);
  // Uploads are filed under the app id, so a new app gets one before it is saved.
  const [draftAppId] = useState(createDraftAppId);
  const appId = initialApp?.id ?? draftAppId;

  const form = useForm<AppFormValues>({
    resolver: zodResolver(schema),
    defaultValues: initialApp
      ? defaultsFromApp(initialApp)
      : {
          mainLocale: DEFAULT_MAIN_LOCALE,
          name: "",
          tagline: "",
          description: "",
          translations: [],
          logoUrl: "",
          screenshots: [{ url: "", caption: "" }],
          links: [{ platform: "web", url: "" }],
          primaryCategoryId: "",
          additionalCategoryIds: [],
          tagsInput: "",
          pricingModel: "free",
          priceText: "",
          vibeTools: "",
          vibeModels: "",
          vibeStack: "",
          buildTimeHours: undefined,
        },
  });

  const {
    register,
    handleSubmit,
    watch,
    setValue,
    setError,
    trigger,
    formState: { errors, isSubmitting },
  } = form;

  const mainLocaleValue = watch("mainLocale");

  // When the UI locale changes the schema is rebuilt; re-validate any fields
  // that already hold values so stale "required" errors clear themselves.
  useEffect(() => {
    trigger(["name", "tagline", "description"]);
  }, [locale, trigger]);

  async function onSubmit(values: AppFormValues) {
    setCreatedSlug(null);
    try {
      const payload = buildAppPayload(values, appId);
      if (isEdit && initialApp) {
        const updatePayload = toUpdatePayload(payload);
        const updated = isOwner
          ? await updateMyApp(locale, initialApp.slug, updatePayload)
          : await updateApp(locale, initialApp.slug, updatePayload);
        setCreatedSlug(updated.slug);
      } else {
        const created = await createApp(locale, payload);
        setCreatedSlug(created.slug);
      }
    } catch (err) {
      const issues = toFormIssues(err, APP_ERROR_MAPPING, {
        slugTaken: t("errors.slugTaken"),
        serverError: t("serverError"),
      });
      for (const issue of issues) {
        setError(issue.field as never, { message: issue.message });
      }
    }
  }

  if (createdSlug) {
    if (isOwner) {
      return (
        <SuccessPanel
          message={isEdit ? tMine("updated") : tMine("submitted")}
          href="/my-apps"
          linkLabel={tMine("backToList")}
        />
      );
    }
    return (
      <SuccessPanel
        message={isEdit ? t("appUpdated") : t("appCreated")}
        href={`/app/${createdSlug}`}
        linkLabel={t("viewApp")}
      />
    );
  }

  return (
    <form
      onSubmit={handleSubmit(onSubmit)}
      className="mx-auto max-w-2xl space-y-6"
    >
      <h1 className="text-2xl font-bold text-gray-900">
        {isOwner
          ? isEdit
            ? tMine("editTitle")
            : tMine("newTitle")
          : isEdit
            ? tAdmin("editAppTitle")
            : tAdmin("addAppTitle")}
      </h1>

      {/* Basics — main locale */}
      <section className={`${sectionCls} space-y-4`}>
        <div className="w-48">
          <label className={labelCls} htmlFor="mainLocale">
            {t("mainLocale")}
          </label>
          <select id="mainLocale" className={inputCls} {...register("mainLocale")}>
            {LOCALES.map((code) => (
              <option key={code} value={code}>
                {LOCALE_LABELS[code]}
              </option>
            ))}
          </select>
          {errors.mainLocale && (
            <p className={errorCls}>{errors.mainLocale.message}</p>
          )}
        </div>

        <div>
          <label className={labelCls} htmlFor="name">
            {t("name")}
          </label>
          <input
            id="name"
            dir={isRtlLocale(mainLocaleValue) ? "rtl" : "ltr"}
            className={inputCls}
            {...register("name")}
          />
          {errors.name && <p className={errorCls}>{errors.name.message}</p>}
        </div>

        <div>
          <label className={labelCls} htmlFor="tagline">
            {t("tagline")}
          </label>
          <input
            id="tagline"
            dir={isRtlLocale(mainLocaleValue) ? "rtl" : "ltr"}
            className={inputCls}
            {...register("tagline")}
          />
          {errors.tagline && (
            <p className={errorCls}>{errors.tagline.message}</p>
          )}
        </div>

        <div>
          <label className={labelCls} htmlFor="description">
            {t("description")}
          </label>
          <textarea
            id="description"
            dir={isRtlLocale(mainLocaleValue) ? "rtl" : "ltr"}
            rows={4}
            className={inputCls}
            {...register("description")}
          />
          {errors.description && (
            <p className={errorCls}>{errors.description.message}</p>
          )}
        </div>

        <div>
          <label className={labelCls} htmlFor="logoUrl">
            {t("logoUrl")}
          </label>
          <input
            id="logoUrl"
            dir="ltr"
            type="url"
            className={inputCls}
            {...register("logoUrl")}
          />
          {errors.logoUrl && (
            <p className={errorCls}>{errors.logoUrl.message}</p>
          )}
          <ImageUploadButton
            appId={appId}
            kind="icons"
            onUploaded={(url) => setValue("logoUrl", url, { shouldValidate: true })}
          />
        </div>
      </section>

      <ScreenshotsField form={form} appId={appId} />

      <LinksField form={form} />

      <TranslationsField form={form} />

      {/* Categories */}
      <section className={`${sectionCls} space-y-3`}>
        <div>
          <label className={labelCls} htmlFor="primaryCategoryId">
            {t("primaryCategory")}
          </label>
          <select
            id="primaryCategoryId"
            className={inputCls}
            {...register("primaryCategoryId")}
          >
            <option value="">{t("selectCategory")}</option>
            {categories.map((cat) => (
              <option key={cat.id} value={cat.id}>
                {cat.icon} {cat.name}
              </option>
            ))}
          </select>
          {errors.primaryCategoryId && (
            <p className={errorCls}>{errors.primaryCategoryId.message}</p>
          )}
        </div>
        <div>
          <span className={labelCls}>{t("additionalCategories")}</span>
          <div className="mt-2 flex flex-wrap gap-3">
            {categories.map((cat) => (
              <label
                key={cat.id}
                className="flex items-center gap-1.5 text-sm text-gray-700"
              >
                <input
                  type="checkbox"
                  value={cat.id}
                  {...register("additionalCategoryIds")}
                />
                {cat.icon} {cat.name}
              </label>
            ))}
          </div>
        </div>
      </section>

      {/* Meta */}
      <section className={`${sectionCls} space-y-4`}>
        <div>
          <label className={labelCls} htmlFor="tagsInput">
            {t("tags")}
          </label>
          <input
            id="tagsInput"
            dir="ltr"
            className={inputCls}
            {...register("tagsInput")}
          />
        </div>
        <div className="grid gap-4 sm:grid-cols-2">
          <div>
            <label className={labelCls} htmlFor="pricingModel">
              {t("pricingModel")}
            </label>
            <select
              id="pricingModel"
              className={inputCls}
              {...register("pricingModel")}
            >
              <option value="free">free</option>
              <option value="freemium">freemium</option>
              <option value="paid">paid</option>
              <option value="subscription">subscription</option>
            </select>
          </div>
          <div>
            <label className={labelCls} htmlFor="priceText">
              {t("priceText")}
            </label>
            <input
              id="priceText"
              className={inputCls}
              {...register("priceText")}
            />
          </div>
        </div>
      </section>

      {/* Vibe coding */}
      <section className={`${sectionCls} space-y-4`}>
        <div className="grid gap-4 sm:grid-cols-3">
          <div>
            <label className={labelCls} htmlFor="vibeTools">
              {t("vibeTools")}
            </label>
            <input
              id="vibeTools"
              dir="ltr"
              className={inputCls}
              {...register("vibeTools")}
            />
          </div>
          <div>
            <label className={labelCls} htmlFor="vibeModels">
              {t("vibeModels")}
            </label>
            <input
              id="vibeModels"
              dir="ltr"
              className={inputCls}
              {...register("vibeModels")}
            />
          </div>
          <div>
            <label className={labelCls} htmlFor="vibeStack">
              {t("vibeStack")}
            </label>
            <input
              id="vibeStack"
              dir="ltr"
              className={inputCls}
              {...register("vibeStack")}
            />
          </div>
        </div>
        <div className="sm:w-48">
          <label className={labelCls} htmlFor="buildTimeHours">
            {t("buildTimeHours")}
          </label>
          <input
            id="buildTimeHours"
            type="number"
            step="0.5"
            min="0"
            className={inputCls}
            {...register("buildTimeHours", {
              setValueAs: (v) =>
                v === "" || v == null || Number.isNaN(Number(v))
                  ? undefined
                  : Number(v),
            })}
          />
          {errors.buildTimeHours && (
            <p className={errorCls}>{errors.buildTimeHours.message}</p>
          )}
        </div>
      </section>

      {errors.root && <p className={errorCls}>{errors.root.message}</p>}

      <button
        type="submit"
        disabled={isSubmitting}
        className={submitCls}
      >
        {isSubmitting ? t("submitting") : t("submit")}
      </button>
    </form>
  );
}
