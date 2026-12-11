import { useParams } from 'react-router-dom'
import TransactionDetailView from '../components/TransactionDetailView.jsx'
import { salesApi } from '../services/orders.js'

export default function SaleDetailPage() {
  const { saleId } = useParams()

  return (
    <TransactionDetailView
      apiClient={salesApi}
      backLabel="Back to sales"
      contactLabel="Customer"
      contactNameField="customer_name"
      emptyContactLabel="Walk-in / no customer"
      eyebrow="TRANSACTIONS"
      listPath="/sales"
      orderId={saleId}
      priceField="unit_price"
      priceLabel="Unit price"
      singularLabel="Sale"
    />
  )
}
