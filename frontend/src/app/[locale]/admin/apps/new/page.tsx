import AppForm from "@/components/forms/AppForm";
import { getCategories } from "@/lib/api";

export default async function NewAppPage({
  params,
}: {
  params: Promise<{ locale: string }>;
}) {
  const { locale } = await params;
  const categories = await getCategories(locale).catch(() => []);

  return (
    <div className="pt-6">
      <AppForm categories={categories} />
    </div>
  );
}
