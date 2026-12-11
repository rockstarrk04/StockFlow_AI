import TransactionListView from '../components/TransactionListView.jsx'
import { purchasesApi } from '../services/orders.js'

export default function PurchasesPage() {
  return (
    <TransactionListView
      apiClient={purchasesApi}
      contactColumnLabel="Supplier"
      contactNameField="supplier_name"
      description="Review recorded purchases and record new stock receipts."
      detailBasePath="/purchases"
      emptyContactLabel="No supplier"
      eyebrow="TRANSACTIONS"
      newButtonLabel="Record purchase"
      newPath="/purchases/new"
      pluralLabel="Purchases"
      searchPlaceholder="Search by supplier, product name, or SKU"
      singularLabel="Purchase"
      title="Purchases"
    />
  )
}
