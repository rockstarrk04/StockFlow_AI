import SimpleEntityManager from '../components/SimpleEntityManager.jsx'
import { suppliersApi } from '../services/contacts.js'

export default function SuppliersPage() {
  return (
    <SimpleEntityManager
      apiClient={suppliersApi}
      description="Manage the suppliers you record purchases from."
      eyebrow="CONTACTS"
      maxNameLength={255}
      pluralLabel="Suppliers"
      searchPlaceholder="Search suppliers by name"
      singularLabel="Supplier"
      title="Suppliers"
    />
  )
}
