import "./globals.css";

// Root layout: pass-through. The locale-aware <html>/<body> with fonts,
// direction (rtl/ltr), and providers live in src/app/[locale]/layout.tsx.
// Rendering <html> here too caused hydration mismatches on its attributes
// (lang/dir/className), since this layout has no access to the locale.
export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return children;
}
