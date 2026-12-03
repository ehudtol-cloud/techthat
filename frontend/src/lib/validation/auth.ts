import { z } from "zod";

import { localeEnum, type Translate } from "@/lib/validation/common";

/** Simple email shape check. The backend performs the authoritative validation. */
const EMAIL_RE = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;

/** Optional http or https URL. An empty string means "no avatar". */
const AVATAR_RE = /^(https?:\/\/\S+)?$/;

/** Passwords must match the backend minimum length. */
const PASSWORD_MIN = 8;

function emailField(t: Translate) {
  return z.string().trim().min(1, t("required")).regex(EMAIL_RE, t("invalidEmail"));
}

function newPasswordField(t: Translate) {
  return z.string().min(PASSWORD_MIN, t("passwordTooShort"));
}

/**
 * Builds the sign-in schema.
 *
 * @param t - Translation function for the `auth.errors` namespace.
 * @returns A zod schema validating `email` and `password`.
 */
export function buildLoginSchema(t: Translate) {
  return z.object({
    email: emailField(t),
    password: z.string().min(1, t("required")),
  });
}

/**
 * Builds the registration schema.
 *
 * @param t - Translation function for the `auth.errors` namespace.
 * @returns A zod schema validating `email` and a new `password`.
 */
export function buildRegisterSchema(t: Translate) {
  return z.object({
    email: emailField(t),
    password: newPasswordField(t),
  });
}

/**
 * Builds the forgot-password schema.
 *
 * @param t - Translation function for the `auth.errors` namespace.
 * @returns A zod schema validating `email`.
 */
export function buildForgotPasswordSchema(t: Translate) {
  return z.object({ email: emailField(t) });
}

/**
 * Builds the reset-password schema. The two password fields must match.
 *
 * @param t - Translation function for the `auth.errors` namespace.
 * @returns A zod schema validating `password` and `confirmPassword`.
 */
export function buildResetPasswordSchema(t: Translate) {
  return z
    .object({
      password: newPasswordField(t),
      confirmPassword: z.string(),
    })
    .refine((v) => v.password === v.confirmPassword, {
      path: ["confirmPassword"],
      message: t("passwordMismatch"),
    });
}

/**
 * Builds the change-password schema. The new password must be confirmed.
 *
 * @param t - Translation function for the `auth.errors` namespace.
 * @returns A zod schema validating `currentPassword`, `newPassword`, and `confirmPassword`.
 */
export function buildChangePasswordSchema(t: Translate) {
  return z
    .object({
      currentPassword: z.string().min(1, t("required")),
      newPassword: newPasswordField(t),
      confirmPassword: z.string(),
    })
    .refine((v) => v.newPassword === v.confirmPassword, {
      path: ["confirmPassword"],
      message: t("passwordMismatch"),
    });
}

/**
 * Builds the profile schema used by the account form.
 *
 * @param t - Translation function for the `auth.errors` namespace.
 * @returns A zod schema validating `displayName`, `avatarUrl`, and `preferredLocale`.
 */
export function buildAccountSchema(t: Translate) {
  return z.object({
    displayName: z
      .string()
      .trim()
      .min(1, t("required"))
      .max(80, t("displayNameTooLong")),
    avatarUrl: z
      .string()
      .trim()
      .refine((v) => AVATAR_RE.test(v), t("avatarUrlInvalid")),
    preferredLocale: localeEnum,
  });
}

export type LoginFormValues = z.infer<ReturnType<typeof buildLoginSchema>>;
export type RegisterFormValues = z.infer<ReturnType<typeof buildRegisterSchema>>;
export type ForgotPasswordFormValues = z.infer<ReturnType<typeof buildForgotPasswordSchema>>;
export type ResetPasswordFormValues = z.infer<ReturnType<typeof buildResetPasswordSchema>>;
export type ChangePasswordFormValues = z.infer<ReturnType<typeof buildChangePasswordSchema>>;
export type AccountFormValues = z.infer<ReturnType<typeof buildAccountSchema>>;
