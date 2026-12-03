// Global 404 for requests that never reach the [locale] segment
// (e.g. unmatched static-looking paths). Locale-aware 404s render via
// src/app/[locale]/not-found.tsx. Rendered inside the root layout, so no
// <html>/<body> tags here.
export default function GlobalNotFound() {
  return (
    <main className="flex min-h-screen flex-col items-center justify-center gap-2 bg-white p-6 text-center font-sans">
      <h1 className="text-2xl font-bold text-gray-900">404 — Page not found</h1>
      <p className="text-sm text-gray-500">העמוד לא נמצא</p>
      <p className="mt-4">
        <a href="/" className="font-medium text-gray-900 hover:underline">
          Back to home / חזרה לדף הבית
        </a>
      </p>
    </main>
  );
}
