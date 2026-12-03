import ResetPasswordForm from "@/components/forms/ResetPasswordForm";

/**
 * Reset-password page. Reads the `token` query parameter from the email link.
 */
export default async function ResetPasswordPage({
  searchParams,
}: {
  searchParams: Promise<{ token?: string }>;
}) {
  const { token } = await searchParams;

  return <ResetPasswordForm token={token || null} />;
}
