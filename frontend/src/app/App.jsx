import { Link, Navigate, Route, Routes } from 'react-router-dom'
import { useAuth } from './useAuth.js'
import ProtectedRoute from './ProtectedRoute.jsx'
import DashboardLayout from '../layouts/DashboardLayout.jsx'
import AuthLayout from '../layouts/AuthLayout.jsx'
import AssistantPage from '../pages/AssistantPage.jsx'
import CategoriesPage from '../pages/CategoriesPage.jsx'
import CustomersPage from '../pages/CustomersPage.jsx'
import DashboardPage from '../pages/DashboardPage.jsx'
import ForecastPage from '../pages/ForecastPage.jsx'
import LoginPage from '../pages/LoginPage.jsx'
import ProductFormPage from '../pages/ProductFormPage.jsx'
import ProductsPage from '../pages/ProductsPage.jsx'
import PurchaseDetailPage from '../pages/PurchaseDetailPage.jsx'
import PurchaseFormPage from '../pages/PurchaseFormPage.jsx'
import PurchasesPage from '../pages/PurchasesPage.jsx'
import RegisterPage from '../pages/RegisterPage.jsx'
import ReportsPage from '../pages/ReportsPage.jsx'
import SaleDetailPage from '../pages/SaleDetailPage.jsx'
import SaleFormPage from '../pages/SaleFormPage.jsx'
import SalesPage from '../pages/SalesPage.jsx'
import SuppliersPage from '../pages/SuppliersPage.jsx'

function NotFoundPage() {
  return (
    <main className="page-message">
      <h1>Page not found</h1>
      <p>The page you requested does not exist.</p>
      <Link to="/login">Return to sign in</Link>
    </main>
  )
}

export default function App() {
  const { verificationError } = useAuth()

  return (
    <>
      {verificationError && (
        <p className="form-feedback form-feedback-error" role="alert">
          We could not verify your saved sign-in. Check your connection and
          refresh the page, or sign in again.
        </p>
      )}
      <Routes>
        <Route path="/" element={<Navigate to="/login" replace />} />
        <Route element={<AuthLayout />}>
          <Route path="/login" element={<LoginPage />} />
          <Route path="/register" element={<RegisterPage />} />
        </Route>
        <Route element={<ProtectedRoute />}>
          <Route element={<DashboardLayout />}>
            <Route path="/dashboard" element={<DashboardPage />} />
            <Route path="/products" element={<ProductsPage />} />
            <Route path="/products/new" element={<ProductFormPage />} />
            <Route path="/products/:productId/edit" element={<ProductFormPage />} />
            <Route path="/categories" element={<CategoriesPage />} />
            <Route path="/suppliers" element={<SuppliersPage />} />
            <Route path="/customers" element={<CustomersPage />} />
            <Route path="/purchases" element={<PurchasesPage />} />
            <Route path="/purchases/new" element={<PurchaseFormPage />} />
            <Route path="/purchases/:purchaseId" element={<PurchaseDetailPage />} />
            <Route path="/sales" element={<SalesPage />} />
            <Route path="/sales/new" element={<SaleFormPage />} />
            <Route path="/sales/:saleId" element={<SaleDetailPage />} />
            <Route path="/reports" element={<ReportsPage />} />
            <Route path="/forecast" element={<ForecastPage />} />
            <Route path="/assistant" element={<AssistantPage />} />
          </Route>
        </Route>
        <Route path="*" element={<NotFoundPage />} />
      </Routes>
    </>
  )
}
