"use client";

import { zodResolver } from "@hookform/resolvers/zod";
import { useLocale, useTranslations } from "next-intl";
import { useEffect, useMemo, useState } from "react";
import { useForm } from "react-hook-form";

import { errorCls, inputCls, labelCls, submitCls, SuccessPanel } from "@/components/forms/formPrimitives";
import { createCategory } from "@/lib/api";
import { toFormIssues, type FormErrorMapping } from "@/lib/api/formErrors";
import { slugify } from "@/lib/slugify";
import type { CategoryOut } from "@/lib/types";
import {
  buildCategorySchema,
  type CategoryFormValues,
} from "@/lib/validation/category";

/** Maps FastAPI 422 locations for category payloads onto CategoryForm field names. */
const CATEGORY_ERROR_MAPPING: FormErrorMapping = {
  mapLoc: ([head, sub]) => {
    if (head === "name") {
      if (sub === "en") return "nameEn";
      if (sub === "he") return "nameHe";
      return null;
    }
    if (head === "slug" || head === "icon" || head === "order" || head === "parentId") {
      return head;
    }
    return null;
  },
};

export default function CategoryForm({
  categories,
}: {
  categories: CategoryOut[];
}) {
  const t = useTranslations("admin.form");
  const tAdmin = useTranslations("admin");
  const locale = useLocale();

  const schema = useMemo(() => buildCategorySchema(t), [t]);
  const [createdSlug, setCreatedSlug] = useState<string | null>(null);

  const {
    register,
    handleSubmit,
    watch,
    setValue,
    setError,
    formState: { errors, isSubmitting, dirtyFields },
  } = useForm<CategoryFormValues>({
    resolver: zodResolver(schema),
    defaultValues: {
      nameEn: "",
      nameHe: "",
      slug: "",
      icon: "",
      order: 0,
      parentId: "",
    },
  });

  const nameEn = watch("nameEn");
  useEffect(() => {
    if (!dirtyFields.slug) {
      setValue("slug", slugify(nameEn));
    }
  }, [nameEn, dirtyFields.slug, setValue]);

  async function onSubmit(values: CategoryFormValues) {
    setCreatedSlug(null);
    try {
      const created = await createCategory(locale, {
        slug: values.slug,
        name: {
          en: values.nameEn,
          ...(values.nameHe?.trim() ? { he: values.nameHe.trim() } : {}),
        },
        icon: values.icon,
        order: values.order,
        parentId: values.parentId || null,
      });
      setCreatedSlug(created.slug);
    } catch (err) {
      const issues = toFormIssues(err, CATEGORY_ERROR_MAPPING, {
        slugTaken: t("errors.slugTaken"),
        serverError: t("serverError"),
      });
      for (const issue of issues) {
        setError(issue.field as keyof CategoryFormValues, { message: issue.message });
      }
    }
  }

  if (createdSlug) {
    return (
      <SuccessPanel
        message={t("categoryCreated")}
        href={`/category/${createdSlug}`}
        linkLabel={t("viewCategory")}
      />
    );
  }

  return (
    <form
      onSubmit={handleSubmit(onSubmit)}
      className="mx-auto max-w-xl space-y-5"
    >
      <h1 className="text-2xl font-bold text-gray-900">
        {tAdmin("addCategoryTitle")}
      </h1>

      <div className="grid gap-4 sm:grid-cols-2">
        <div>
          <label className={labelCls} htmlFor="nameEn">
            {t("nameEn")}
          </label>
          <input id="nameEn" className={inputCls} {...register("nameEn")} />
          {errors.nameEn && (
            <p className={errorCls}>{errors.nameEn.message}</p>
          )}
        </div>
        <div>
          <label className={labelCls} htmlFor="nameHe">
            {t("nameHe")}
          </label>
          <input
            id="nameHe"
            dir="rtl"
            className={inputCls}
            {...register("nameHe")}
          />
          {errors.nameHe && (
            <p className={errorCls}>{errors.nameHe.message}</p>
          )}
        </div>
      </div>

      <div>
        <label className={labelCls} htmlFor="slug">
          {t("slug")}
        </label>
        <input
          id="slug"
          dir="ltr"
          className={inputCls}
          {...register("slug")}
        />
        <p className="mt-1 text-xs text-gray-400">{t("slugHelp")}</p>
        {errors.slug && <p className={errorCls}>{errors.slug.message}</p>}
      </div>

      <div className="grid gap-4 sm:grid-cols-2">
        <div>
          <label className={labelCls} htmlFor="icon">
            {t("icon")}
          </label>
          <input id="icon" className={inputCls} {...register("icon")} />
          {errors.icon && <p className={errorCls}>{errors.icon.message}</p>}
        </div>
        <div>
          <label className={labelCls} htmlFor="order">
            {t("order")}
          </label>
          <input
            id="order"
            type="number"
            className={inputCls}
            {...register("order", { valueAsNumber: true })}
          />
          {errors.order && <p className={errorCls}>{errors.order.message}</p>}
        </div>
      </div>

      <div>
        <label className={labelCls} htmlFor="parentId">
          {t("parentCategory")}
        </label>
        <select id="parentId" className={inputCls} {...register("parentId")}>
          <option value="">{t("noParent")}</option>
          {categories.map((cat) => (
            <option key={cat.id} value={cat.id}>
              {cat.icon} {cat.name}
            </option>
          ))}
        </select>
        {errors.parentId && (
          <p className={errorCls}>{errors.parentId.message}</p>
        )}
      </div>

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
