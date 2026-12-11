import { useState } from 'react'
import { Link, useLocation, useNavigate } from 'react-router-dom'
import { useAuth } from '../app/useAuth.js'
import FormField from '../components/FormField.jsx'
import { getApiFieldError } from '../services/api.js'

export default function LoginPage() {
  const navigate = useNavigate()
  const location = useLocation()
  const { signIn } = useAuth()
  const [isSubmitting, setIsSubmitting] = useState(false)
  const [formError, setFormError] = useState('')
  const [fieldErrors, setFieldErrors] = useState({})
  const registrationComplete = location.state?.registrationComplete

  async function handleSubmit(event) {
    event.preventDefault()
    setIsSubmitting(true)
    setFormError('')
    setFieldErrors({})

    const formData = new FormData(event.currentTarget)
    const credentials = {
      username: formData.get('username'),
      password: formData.get('password'),
    }

    try {
      await signIn(credentials)
      navigate('/dashboard', { replace: true })
    } catch (error) {
      const usernameError = getApiFieldError(error, 'username')
      const passwordError = getApiFieldError(error, 'password')
      setFieldErrors({ username: usernameError, password: passwordError })
      setFormError(
        usernameError || passwordError
          ? 'Please check the highlighted fields.'
          : error instanceof Error
            ? error.message
            : 'Unable to sign in. Please try again.',
      )
    } finally {
      setIsSubmitting(false)
    }
  }

  return (
    <section className="auth-card" aria-labelledby="login-title">
      <h1 id="login-title">Sign in</h1>
      <p>Access your StockFlow AI workspace.</p>
      {registrationComplete && (
        <p className="form-feedback form-feedback-success" role="status">
          Your account is ready. Sign in to continue.
        </p>
      )}
      {formError && (
        <p className="form-feedback form-feedback-error" role="alert">
          {formError}
        </p>
      )}
      <form className="form-stack" onSubmit={handleSubmit}>
        <FormField
          autoComplete="username"
          error={fieldErrors.username}
          id="login-username"
          label="Username"
          name="username"
          required
        />
        <FormField
          autoComplete="current-password"
          error={fieldErrors.password}
          id="login-password"
          label="Password"
          name="password"
          required
          type="password"
        />
        <button
          className="primary-button"
          disabled={isSubmitting}
          type="submit"
        >
          {isSubmitting ? 'Signing in...' : 'Sign in'}
        </button>
      </form>
      <p className="auth-switch">
        New to StockFlow? <Link to="/register">Create an account</Link>
      </p>
    </section>
  )
}
