import LoginForm from "@/components/forms/LoginForm";
import { isSafeNextPath } from "@/lib/auth/redirect";

/**
 * Sign-in page. `next` is a locale-less path to return to; anything unsafe falls back to "/".
 * `error` is set by the Google callback when the OAuth flow fails.
 */
export default async function LoginPage({
  searchParams,
}: {
  searchParams: Promise<{ next?: string; error?: string }>;
}) {
  const { next, error } = await searchParams;
  const safeNext = isSafeNextPath(next) ? next : "/";

  return <LoginForm next={safeNext} googleFailed={Boolean(error)} />;
}
