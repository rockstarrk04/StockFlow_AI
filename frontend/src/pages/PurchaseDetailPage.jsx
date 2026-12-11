import { useParams } from 'react-router-dom'
import TransactionDetailView from '../components/TransactionDetailView.jsx'
import { purchasesApi } from '../services/orders.js'

export default function PurchaseDetailPage() {
  const { purchaseId } = useParams()

  return (
    <TransactionDetailView
      apiClient={purchasesApi}
      backLabel="Back to purchases"
      contactLabel="Supplier"
      contactNameField="supplier_name"
      emptyContactLabel="No supplier"
      eyebrow="TRANSACTIONS"
      listPath="/purchases"
      orderId={purchaseId}
      priceField="unit_cost"
      priceLabel="Unit cost"
      singularLabel="Purchase"
    />
  )
}
