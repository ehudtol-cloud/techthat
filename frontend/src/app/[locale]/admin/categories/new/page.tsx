import CategoryForm from "@/components/forms/CategoryForm";
import { getCategories } from "@/lib/api";

export default async function NewCategoryPage({
  params,
}: {
  params: Promise<{ locale: string }>;
}) {
  const { locale } = await params;
  const categories = await getCategories(locale).catch(() => []);

  return (
    <div className="pt-6">
      <CategoryForm categories={categories} />
    </div>
  );
}
