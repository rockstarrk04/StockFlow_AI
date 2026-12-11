import TransactionFormView from '../components/TransactionFormView.jsx'
import { listAllActiveSuppliers } from '../services/contacts.js'
import { purchasesApi } from '../services/orders.js'

export default function PurchaseFormPage() {
  return (
    <TransactionFormView
      apiClient={purchasesApi}
      backLabel="Back to purchases"
      contactField="supplier"
      contactLabel="Supplier (optional)"
      description="Record a multi-item purchase. Submitting increases product stock and records stock movements."
      detailBasePath="/purchases"
      emptyContactOption="No supplier selected"
      eyebrow="TRANSACTIONS"
      isSale={false}
      listPath="/purchases"
      loadContacts={listAllActiveSuppliers}
      priceField="unit_cost"
      priceLabel="Unit cost"
      singularLabel="Purchase"
      submitLabel="Record purchase"
      title="Record purchase"
    />
  )
}
