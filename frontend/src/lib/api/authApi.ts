import type {
  LoginInPayload,
  OkOut,
  RegisterInPayload,
  UserOut,
} from "@/lib/types";

import { request } from "./client";

/**
 * Creates an account and starts email verification.
 *
 * @param payload - Email address and password (at least 8 characters).
 * @returns The newly created user.
 * @throws ApiError with status 409 when the email is already registered, or 422 for invalid input.
 */
export function register(payload: RegisterInPayload): Promise<UserOut> {
  return request<UserOut>("/api/auth/register", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

/**
 * Signs in with email and password. The backend sets the access and refresh cookies.
 *
 * @param payload - Email address and password.
 * @returns The signed-in user.
 * @throws ApiError with status 401 for wrong credentials or a temporary lockout after repeated failures.
 */
export function login(payload: LoginInPayload): Promise<UserOut> {
  return request<UserOut>("/api/auth/login", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

/**
 * Ends the current session and clears the session cookies.
 *
 * @returns Nothing on success.
 * @throws ApiError when the request fails.
 */
export function logout(): Promise<void> {
  return request<void>("/api/auth/logout", { method: "POST" });
}

/**
 * Returns the signed-in user for the current access cookie.
 *
 * @param init - Optional fetch options. On the server, pass `headers.cookie` to forward the browser cookies.
 * @returns The signed-in user.
 * @throws ApiError with status 401 when there is no valid session.
 */
export function getMe(init?: RequestInit): Promise<UserOut> {
  return request<UserOut>("/api/auth/me", init);
}

/**
 * Confirms an email address with the token from the verification link.
 *
 * @param token - Verification token from the email link.
 * @returns An acknowledgement.
 * @throws ApiError with status 400 when the token is invalid or expired.
 */
export function verifyEmail(token: string): Promise<OkOut> {
  return request<OkOut>("/api/auth/verify-email", {
    method: "POST",
    body: JSON.stringify({ token }),
  });
}

/**
 * Sends a new verification email to the signed-in user.
 *
 * @param email - Address that should receive the verification link.
 * @returns An acknowledgement. The response does not reveal whether the address exists.
 * @throws ApiError when the request fails or is rate limited (429).
 */
export function resendVerification(email: string): Promise<OkOut> {
  return request<OkOut>("/api/auth/resend-verification", {
    method: "POST",
    body: JSON.stringify({ email }),
  });
}

/**
 * Starts a password reset by emailing a reset link.
 *
 * @param email - Account email address.
 * @returns An acknowledgement. The response is the same whether or not the account exists.
 * @throws ApiError when the request fails or is rate limited (429).
 */
export function forgotPassword(email: string): Promise<OkOut> {
  return request<OkOut>("/api/auth/forgot-password", {
    method: "POST",
    body: JSON.stringify({ email }),
  });
}

/**
 * Sets a new password using the token from the reset link.
 *
 * @param token - Reset token from the email link.
 * @param password - New password (at least 8 characters).
 * @returns An acknowledgement.
 * @throws ApiError with status 400 when the token is invalid or expired, or 422 for a short password.
 */
export function resetPassword(token: string, password: string): Promise<OkOut> {
  return request<OkOut>("/api/auth/reset-password", {
    method: "POST",
    body: JSON.stringify({ token, password }),
  });
}

/**
 * Changes the password of the signed-in user and signs out their other sessions.
 *
 * @param currentPassword - The existing password, used to confirm the change.
 * @param newPassword - New password (at least 8 characters).
 * @returns Nothing on success.
 * @throws ApiError with status 400 when the current password is wrong or the account has no password.
 */
export function changePassword(
  currentPassword: string,
  newPassword: string,
): Promise<void> {
  return request<void>("/api/auth/change-password", {
    method: "POST",
    body: JSON.stringify({
      current_password: currentPassword,
      new_password: newPassword,
    }),
  });
}

/**
 * Builds the URL that starts Google sign-in. Use it as a link, not a fetch, because the backend redirects to Google.
 *
 * @param locale - Locale for the post-login experience ("en" or "he").
 * @param next - Same-site relative path to return to after sign-in.
 * @returns A relative URL that the browser follows to `/api/auth/google/login`.
 */
export function googleLoginUrl(locale: string, next: string): string {
  const params = new URLSearchParams({ locale, next });
  return `/api/auth/google/login?${params.toString()}`;
}
