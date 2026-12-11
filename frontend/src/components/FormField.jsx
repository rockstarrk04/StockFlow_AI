export default function FormField({
  autoComplete,
  id,
  label,
  name,
  error = '',
  required = false,
  type = 'text',
}) {
  const errorId = `${id}-error`

  return (
    <label className="form-field" htmlFor={id}>
      <span>{label}</span>
      <input
        aria-describedby={error ? errorId : undefined}
        aria-invalid={Boolean(error)}
        autoComplete={autoComplete}
        id={id}
        name={name}
        required={required}
        type={type}
      />
      {error && (
        <span className="form-field-error" id={errorId}>
          {error}
        </span>
      )}
    </label>
  )
}
