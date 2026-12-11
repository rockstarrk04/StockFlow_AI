import SimpleEntityManager from '../components/SimpleEntityManager.jsx'
import { categoriesApi } from '../services/inventory.js'

export default function CategoriesPage() {
  return (
    <SimpleEntityManager
      apiClient={categoriesApi}
      description="Organize your business catalog with product categories."
      eyebrow="INVENTORY"
      maxNameLength={100}
      pluralLabel="Categories"
      searchPlaceholder="Search categories by name"
      singularLabel="Category"
      title="Categories"
    />
  )
}
