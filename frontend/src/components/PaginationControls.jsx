export default function PaginationControls({
  count,
  hasNext,
  hasPrevious,
  isLoading = false,
  onPageChange,
  page,
  pageSize = 20,
}) {
  if (!count) {
    return null
  }

  const totalPages = Math.max(1, Math.ceil(count / pageSize))

  return (
    <div className="pagination-bar" aria-label="Pagination">
      <p className="pagination-summary">
        Page {page} of {totalPages} ({count}{' '}
        {count === 1 ? 'record' : 'records'})
      </p>
      <div className="pagination-actions">
        <button
          className="secondary-button"
          disabled={isLoading || !hasPrevious || page <= 1}
          onClick={() => onPageChange(page - 1)}
          type="button"
        >
          Previous
        </button>
        <button
          className="secondary-button"
          disabled={isLoading || !hasNext}
          onClick={() => onPageChange(page + 1)}
          type="button"
        >
          Next
        </button>
      </div>
    </div>
  )
}
