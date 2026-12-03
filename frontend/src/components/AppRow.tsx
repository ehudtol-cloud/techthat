import type { ReactNode } from "react";

export default function AppRow({
  title,
  children,
}: {
  title: string;
  children: ReactNode;
}) {
  return (
    <section className="mt-8">
      <h2 className="px-1 text-lg font-bold text-gray-900">{title}</h2>
      <div className="scrollbar-hide -mx-1 mt-3 flex gap-3 overflow-x-auto px-1 pb-2">
        {children}
      </div>
    </section>
  );
}
