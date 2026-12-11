import TransactionListView from '../components/TransactionListView.jsx'
import { salesApi } from '../services/orders.js'

export default function SalesPage() {
  return (
    <TransactionListView
      apiClient={salesApi}
      contactColumnLabel="Customer"
      contactNameField="customer_name"
      description="Review recorded sales and create new customer orders."
      detailBasePath="/sales"
      emptyContactLabel="Walk-in / no customer"
      eyebrow="TRANSACTIONS"
      newButtonLabel="Record sale"
      newPath="/sales/new"
      pluralLabel="Sales"
      searchPlaceholder="Search by customer, product name, or SKU"
      singularLabel="Sale"
      title="Sales"
    />
  )
}
