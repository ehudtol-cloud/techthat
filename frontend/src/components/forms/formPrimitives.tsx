import { Link } from "@/i18n/navigation";

/** Shared Tailwind class names for admin forms. */
export const inputCls =
  "w-full rounded-xl border border-gray-200 bg-white px-3 py-2 text-sm outline-none transition focus:border-gray-300 focus:ring-2 focus:ring-gray-100";
export const labelCls = "block text-sm font-medium text-gray-700";
export const errorCls = "mt-1 text-xs text-red-600";
export const sectionCls = "rounded-2xl border border-gray-100 bg-white p-4 shadow-sm";
export const addBtnCls =
  "rounded-lg border border-gray-200 px-3 py-1.5 text-xs font-medium text-gray-700 transition hover:bg-gray-50";
export const removeBtnCls = "text-xs font-medium text-red-600 hover:underline";
export const selectCls =
  "rounded-xl border border-gray-200 bg-white px-3 py-2 text-sm outline-none transition focus:border-gray-300 focus:ring-2 focus:ring-gray-100";
export const submitCls =
  "rounded-xl bg-gray-900 px-5 py-2.5 text-sm font-semibold text-white transition hover:bg-gray-700 disabled:opacity-50";

/**
 * Confirmation shown after a successful save, with a link to the saved resource.
 *
 * @param message - Localized success text.
 * @param href - Destination of the link (e.g. the app or category page).
 * @param linkLabel - Localized link text.
 */
export function SuccessPanel({
  message,
  href,
  linkLabel,
}: {
  message: string;
  href: string;
  linkLabel: string;
}) {
  return (
    <div className="mx-auto max-w-xl rounded-2xl border border-green-100 bg-green-50 p-6 text-center">
      <p className="text-sm font-medium text-green-800">{message}</p>
      <Link
        href={href}
        className="mt-3 inline-block rounded-xl bg-gray-900 px-5 py-2.5 text-sm font-semibold text-white transition hover:bg-gray-700"
      >
        {linkLabel}
      </Link>
    </div>
  );
}
