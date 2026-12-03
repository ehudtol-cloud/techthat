import VerifyEmailPanel from "@/components/auth/VerifyEmailPanel";

/**
 * Email verification page. Reads the `token` query parameter from the email link.
 */
export default async function VerifyEmailPage({
  searchParams,
}: {
  searchParams: Promise<{ token?: string }>;
}) {
  const { token } = await searchParams;

  return <VerifyEmailPanel token={token || null} />;
}
