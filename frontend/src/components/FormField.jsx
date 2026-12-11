export default function FormField({
  as = 'input',
  autoComplete,
  children,
  disabled = false,
  error = '',
  hint = '',
  id,
  label,
  maxLength,
  min,
  name,
  onChange,
  placeholder,
  required = false,
  rows = 3,
  step,
  type = 'text',
  value,
}) {
  const errorId = `${id}-error`
  const hintId = `${id}-hint`
  const describedBy = [hint ? hintId : null, error ? errorId : null]
    .filter(Boolean)
    .join(' ')

  const commonProps = {
    'aria-describedby': describedBy || undefined,
    'aria-invalid': Boolean(error),
    disabled,
    id,
    name,
    required,
    ...(value !== undefined ? { value } : {}),
    ...(onChange ? { onChange } : {}),
  }

  let control
  if (as === 'select') {
    control = <select {...commonProps}>{children}</select>
  } else if (as === 'textarea') {
    control = (
      <textarea
        {...commonProps}
        maxLength={maxLength}
        placeholder={placeholder}
        rows={rows}
      />
    )
  } else {
    control = (
      <input
        {...commonProps}
        autoComplete={autoComplete}
        maxLength={maxLength}
        min={min}
        placeholder={placeholder}
        step={step}
        type={type}
      />
    )
  }

  return (
    <label className="form-field" htmlFor={id}>
      <span>{label}</span>
      {control}
      {hint && (
        <span className="form-field-hint" id={hintId}>
          {hint}
        </span>
      )}
      {error && (
        <span className="form-field-error" id={errorId}>
          {error}
        </span>
      )}
    </label>
  )
}
