"use client";

import { useTranslations } from "next-intl";
import type { UseFormReturn } from "react-hook-form";
import { useFieldArray } from "react-hook-form";

import { LOCALES } from "@/i18n/routing";
import { isRtlLocale } from "@/lib/appForm";
import { LOCALE_LABELS, PLATFORMS } from "@/lib/constants";
import type { AppFormValues } from "@/lib/validation/app";

import {
  addBtnCls,
  errorCls,
  inputCls,
  labelCls,
  removeBtnCls,
  sectionCls,
  selectCls,
} from "./formPrimitives";
import { ImageUploadButton } from "./ImageUploadButton";

/** Props shared by the app form field-array sections. */
type FieldListProps = { form: UseFormReturn<AppFormValues> };

/** Screenshot URL and caption rows, each with a browse control that uploads to Cloudinary. */
export function ScreenshotsField({ form, appId }: FieldListProps & { appId: string }) {
  const t = useTranslations("admin.form");
  const { control, register, setValue, formState: { errors } } = form;
  const screenshots = useFieldArray({ control, name: "screenshots" });

  return (
    <section className={`${sectionCls} space-y-3`}>
      <h2 className="text-sm font-semibold text-gray-900">{t("screenshots")}</h2>
      {screenshots.fields.map((field, i) => (
        <div key={field.id} className="flex items-start gap-2">
          <div className="grid flex-1 gap-2 sm:grid-cols-2">
            <div>
              <input
                dir="ltr"
                placeholder={t("screenshotUrl")}
                className={inputCls}
                {...register(`screenshots.${i}.url`)}
              />
              {errors.screenshots?.[i]?.url && (
                <p className={errorCls}>{errors.screenshots[i]?.url?.message}</p>
              )}
              <ImageUploadButton
                appId={appId}
                kind="screenshots"
                onUploaded={(url) =>
                  setValue(`screenshots.${i}.url`, url, { shouldValidate: true })
                }
              />
            </div>
            <input
              placeholder={t("caption")}
              className={inputCls}
              {...register(`screenshots.${i}.caption`)}
            />
          </div>
          <button
            type="button"
            onClick={() => screenshots.remove(i)}
            className={removeBtnCls}
          >
            {t("remove")}
          </button>
        </div>
      ))}
      <button
        type="button"
        onClick={() => screenshots.append({ url: "", caption: "" })}
        className={addBtnCls}
      >
        + {t("addScreenshot")}
      </button>
    </section>
  );
}

/** Store link rows (platform and URL). */
export function LinksField({ form }: FieldListProps) {
  const t = useTranslations("admin.form");
  const { control, register, formState: { errors } } = form;
  const links = useFieldArray({ control, name: "links" });

  const platformLabels = {
    ios: t("platformIos"),
    android: t("platformAndroid"),
    web: t("platformWeb"),
  } as const;

  return (
    <section className={`${sectionCls} space-y-3`}>
      <h2 className="text-sm font-semibold text-gray-900">{t("links")}</h2>
      {links.fields.map((field, i) => (
        <div key={field.id} className="flex items-center gap-2">
          <select
            className={`${selectCls} w-32 shrink-0`}
            {...register(`links.${i}.platform`)}
          >
            {PLATFORMS.map((platform) => (
              <option key={platform} value={platform}>
                {platformLabels[platform]}
              </option>
            ))}
          </select>
          <div className="min-w-0 flex-1">
            <input
              dir="ltr"
              type="url"
              placeholder={t("linkUrl")}
              className={inputCls}
              {...register(`links.${i}.url`)}
            />
            {errors.links?.[i]?.url && (
              <p className={errorCls}>{errors.links[i]?.url?.message}</p>
            )}
          </div>
          <button
            type="button"
            onClick={() => links.remove(i)}
            className={`${removeBtnCls} shrink-0`}
          >
            {t("remove")}
          </button>
        </div>
      ))}
      {errors.links?.message && <p className={errorCls}>{errors.links.message}</p>}
      <button
        type="button"
        onClick={() => links.append({ platform: "web", url: "" })}
        className={addBtnCls}
      >
        + {t("addLink")}
      </button>
    </section>
  );
}

/** Additional-locale translation blocks (name, tagline, description). */
export function TranslationsField({ form }: FieldListProps) {
  const t = useTranslations("admin.form");
  const { control, register, watch, formState: { errors } } = form;
  const translations = useFieldArray({ control, name: "translations" });

  return (
    <section className={`${sectionCls} space-y-4`}>
      <h2 className="text-sm font-semibold text-gray-900">{t("translations")}</h2>
      {translations.fields.map((field, i) => {
        const code = watch(`translations.${i}.locale`) ?? "";
        const dir = isRtlLocale(code) ? "rtl" : "ltr";
        return (
          <div key={field.id} className="space-y-3 rounded-xl border border-gray-100 p-3">
            <div className="flex items-center justify-between gap-3">
              <div className="w-48">
                <label className={labelCls}>{t("localeCode")}</label>
                <select className={inputCls} {...register(`translations.${i}.locale`)}>
                  {LOCALES.map((loc) => (
                    <option key={loc} value={loc}>
                      {LOCALE_LABELS[loc]}
                    </option>
                  ))}
                </select>
                {errors.translations?.[i]?.locale && (
                  <p className={errorCls}>{errors.translations[i]?.locale?.message}</p>
                )}
              </div>
              <button
                type="button"
                onClick={() => translations.remove(i)}
                className={removeBtnCls}
              >
                {t("remove")}
              </button>
            </div>
            <div>
              <label className={labelCls}>{t("name")}</label>
              <input dir={dir} className={inputCls} {...register(`translations.${i}.name`)} />
              {errors.translations?.[i]?.name && (
                <p className={errorCls}>{errors.translations[i]?.name?.message}</p>
              )}
            </div>
            <div>
              <label className={labelCls}>{t("tagline")}</label>
              <input
                dir={dir}
                className={inputCls}
                {...register(`translations.${i}.tagline`)}
              />
              {errors.translations?.[i]?.tagline && (
                <p className={errorCls}>{errors.translations[i]?.tagline?.message}</p>
              )}
            </div>
            <div>
              <label className={labelCls}>{t("description")}</label>
              <textarea
                dir={dir}
                rows={3}
                className={inputCls}
                {...register(`translations.${i}.description`)}
              />
              {errors.translations?.[i]?.description && (
                <p className={errorCls}>{errors.translations[i]?.description?.message}</p>
              )}
            </div>
          </div>
        );
      })}
      <button
        type="button"
        onClick={() => {
          const main = form.getValues("mainLocale");
          translations.append({
            locale: LOCALES.find((l) => l !== main) ?? LOCALES[0],
            name: "",
            tagline: "",
            description: "",
          });
        }}
        className={addBtnCls}
      >
        + {t("addLocale")}
      </button>
    </section>
  );
}
