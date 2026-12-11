import { useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import FormField from '../components/FormField.jsx'
import { getApiFieldError } from '../services/api.js'
import { registerOwner } from '../services/auth.js'

export default function RegisterPage() {
  const navigate = useNavigate()
  const [isSubmitting, setIsSubmitting] = useState(false)
  const [formError, setFormError] = useState('')
  const [fieldErrors, setFieldErrors] = useState({})

  async function handleSubmit(event) {
    event.preventDefault()
    setIsSubmitting(true)
    setFormError('')
    setFieldErrors({})

    const formData = new FormData(event.currentTarget)
    const registration = {
      business_name: formData.get('business_name'),
      username: formData.get('username'),
      password: formData.get('password'),
    }
    const email = formData.get('email')
    if (email) {
      registration.email = email
    }

    try {
      await registerOwner(registration)
      navigate('/login', {
        replace: true,
        state: { registrationComplete: true },
      })
    } catch (error) {
      const errors = {
        business_name: getApiFieldError(error, 'business_name'),
        email: getApiFieldError(error, 'email'),
        password: getApiFieldError(error, 'password'),
        username: getApiFieldError(error, 'username'),
      }
      setFieldErrors(errors)
      setFormError(
        Object.values(errors).some(Boolean)
          ? 'Please check the highlighted fields.'
          : error instanceof Error
            ? error.message
            : 'Unable to create your account. Please try again.',
      )
    } finally {
      setIsSubmitting(false)
    }
  }

  return (
    <section className="auth-card" aria-labelledby="register-title">
      <h1 id="register-title">Create your business account</h1>
      <p>Set up an owner account for your business.</p>
      {formError && (
        <p className="form-feedback form-feedback-error" role="alert">
          {formError}
        </p>
      )}
      <form className="form-stack" onSubmit={handleSubmit}>
        <FormField
          autoComplete="organization"
          error={fieldErrors.business_name}
          id="register-business"
          label="Business name"
          name="business_name"
          required
        />
        <FormField
          autoComplete="username"
          error={fieldErrors.username}
          id="register-username"
          label="Username"
          name="username"
          required
        />
        <FormField
          autoComplete="email"
          error={fieldErrors.email}
          id="register-email"
          label="Email (optional)"
          name="email"
          type="email"
        />
        <FormField
          autoComplete="new-password"
          error={fieldErrors.password}
          id="register-password"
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
          {isSubmitting ? 'Creating account...' : 'Create account'}
        </button>
      </form>
      <p className="auth-switch">
        Already registered? <Link to="/login">Sign in</Link>
      </p>
    </section>
  )
}
