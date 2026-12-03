"use client";

import { zodResolver } from "@hookform/resolvers/zod";
import { useTranslations } from "next-intl";
import { useMemo, useState } from "react";
import { useForm } from "react-hook-form";

import { errorCls, inputCls, labelCls, submitCls } from "@/components/forms/formPrimitives";
import { sendContactMessage } from "@/lib/api";
import { buildContactSchema, type ContactFormValues } from "@/lib/validation/contact";

/**
 * Contact form. Sends the message to the site contact address.
 *
 * Output: the form, replaced by a confirmation message after a successful send.
 */
export default function ContactForm() {
  const t = useTranslations("contact");
  const tErr = useTranslations("contact.errors");
  const [sent, setSent] = useState(false);

  const schema = useMemo(() => buildContactSchema(tErr), [tErr]);

  const {
    register,
    handleSubmit,
    setError,
    formState: { errors, isSubmitting },
  } = useForm<ContactFormValues>({
    resolver: zodResolver(schema),
    defaultValues: { name: "", email: "", message: "" },
  });

  async function onSubmit(values: ContactFormValues) {
    try {
      await sendContactMessage(values);
      setSent(true);
    } catch {
      setError("root", { message: tErr("serverError") });
    }
  }

  return (
    <div className="mx-auto max-w-xl space-y-5 pt-10">
      <h1 className="text-2xl font-bold text-gray-900">{t("title")}</h1>

      {sent ? (
        <p className="text-sm text-green-700">{t("success")}</p>
      ) : (
        <form onSubmit={handleSubmit(onSubmit)} className="space-y-5">
          <p className="text-sm text-gray-600">{t("description")}</p>

          <div className="space-y-1">
            <label htmlFor="name" className={labelCls}>
              {t("fields.name")}
            </label>
            <input id="name" type="text" autoComplete="name" className={inputCls} {...register("name")} />
            {errors.name && <p className={errorCls}>{errors.name.message}</p>}
          </div>

          <div className="space-y-1">
            <label htmlFor="email" className={labelCls}>
              {t("fields.email")}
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
            <label htmlFor="message" className={labelCls}>
              {t("fields.message")}
            </label>
            <textarea id="message" rows={6} className={inputCls} {...register("message")} />
            {errors.message && <p className={errorCls}>{errors.message.message}</p>}
          </div>

          {errors.root && <p className="text-sm text-red-600">{errors.root.message}</p>}

          <button type="submit" disabled={isSubmitting} className={`${submitCls} w-full`}>
            {isSubmitting ? t("submitting") : t("submit")}
          </button>
        </form>
      )}
    </div>
  );
}
