import { getCategoriesCached } from "@/lib/api/serverCache";

import CategoryChips from "./CategoryChips";

export default async function CategoryBar({ locale }: { locale: string }) {
  const categories = await getCategoriesCached(locale).catch(() => []);
  return <CategoryChips categories={categories} />;
}
