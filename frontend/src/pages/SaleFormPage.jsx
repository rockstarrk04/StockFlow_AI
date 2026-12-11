import TransactionFormView from '../components/TransactionFormView.jsx'
import { listAllActiveCustomers } from '../services/contacts.js'
import { salesApi } from '../services/orders.js'

export default function SaleFormPage() {
  return (
    <TransactionFormView
      apiClient={salesApi}
      backLabel="Back to sales"
      contactField="customer"
      contactLabel="Customer (optional)"
      description="Record a multi-item sale. Quantities are checked against available stock both here and on the server."
      detailBasePath="/sales"
      emptyContactOption="No customer selected"
      eyebrow="TRANSACTIONS"
      isSale
      listPath="/sales"
      loadContacts={listAllActiveCustomers}
      priceField="unit_price"
      priceLabel="Unit price"
      singularLabel="Sale"
      submitLabel="Record sale"
      title="Record sale"
    />
  )
}
