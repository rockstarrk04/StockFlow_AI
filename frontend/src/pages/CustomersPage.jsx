import SimpleEntityManager from '../components/SimpleEntityManager.jsx'
import { customersApi } from '../services/contacts.js'

export default function CustomersPage() {
  return (
    <SimpleEntityManager
      apiClient={customersApi}
      description="Manage the customers you record sales for."
      eyebrow="CONTACTS"
      maxNameLength={255}
      pluralLabel="Customers"
      searchPlaceholder="Search customers by name"
      singularLabel="Customer"
      title="Customers"
    />
  )
}
