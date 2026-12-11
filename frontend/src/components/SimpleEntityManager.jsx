import { useEffect, useState } from 'react'
import { useAuth } from '../app/useAuth.js'
import { getApiErrorMessage, getApiFieldError } from '../services/api.js'
import { validateSimpleName } from '../utils/validation.js'
import ConfirmDialog from './ConfirmDialog.jsx'
import FormField from './FormField.jsx'
import PaginationControls from './PaginationControls.jsx'
import StatusBanner from './StatusBanner.jsx'

const emptyListState = {
  count: 0,
  error: '',
  hasNext: false,
  hasPrevious: false,
  items: [],
  key: null,
}

export default function SimpleEntityManager({
  apiClient,
  description,
  eyebrow,
  maxNameLength = 255,
  pluralLabel,
  searchPlaceholder,
  singularLabel,
  title,
}) {
  const { activeBusinessId, activeMembership, csrfToken } = useAuth()
  const isAdmin = activeMembership?.role === 'admin'
  const entityIdPrefix = singularLabel.toLowerCase().replace(/\s+/g, '-')

  const [listState, setListState] = useState(emptyListState)
  const [page, setPage] = useState(1)
  const [reloadTick, setReloadTick] = useState(0)

  const [searchInput, setSearchInput] = useState('')
  const [appliedSearch, setAppliedSearch] = useState('')
  const [archiveFilter, setArchiveFilter] = useState('false')

  const [newName, setNewName] = useState('')
  const [createError, setCreateError] = useState('')
  const [isCreating, setIsCreating] = useState(false)

  const [editingId, setEditingId] = useState(null)
  const [editingName, setEditingName] = useState('')
  const [editError, setEditError] = useState('')
  const [isSavingEdit, setIsSavingEdit] = useState(false)

  const [archiveTarget, setArchiveTarget] = useState(null)
  const [isArchiving, setIsArchiving] = useState(false)
  const [feedback, setFeedback] = useState(null)

  const requestKey = activeBusinessId
    ? `${activeBusinessId}|${archiveFilter}|${page}|${appliedSearch}|${reloadTick}`
    : null
  const isLoading = Boolean(requestKey) && listState.key !== requestKey
  const items = activeBusinessId ? listState.items : []
  const count = activeBusinessId ? listState.count : 0
  const hasNext = activeBusinessId ? listState.hasNext : false
  const hasPrevious = activeBusinessId ? listState.hasPrevious : false
  const loadError = activeBusinessId ? listState.error : ''

  useEffect(() => {
    if (!requestKey) {
      return undefined
    }

    const controller = new AbortController()

    apiClient
      .list(
        activeBusinessId,
        {
          is_archived: archiveFilter,
          page,
          page_size: 20,
          search: appliedSearch,
        },
        { signal: controller.signal },
      )
      .then((data) => {
        setListState({
          count: data.count ?? 0,
          error: '',
          hasNext: Boolean(data.next),
          hasPrevious: Boolean(data.previous),
          items: data.results || [],
          key: requestKey,
        })
      })
      .catch((error) => {
        if (error?.name === 'AbortError') {
          return
        }
        setListState({
          count: 0,
          error: getApiErrorMessage(
            error,
            `Unable to load ${pluralLabel.toLowerCase()}. Please try again.`,
          ),
          hasNext: false,
          hasPrevious: false,
          items: [],
          key: requestKey,
        })
      })

    return () => controller.abort()
  }, [
    activeBusinessId,
    apiClient,
    appliedSearch,
    archiveFilter,
    page,
    pluralLabel,
    requestKey,
  ])

  async function handleCreateSubmit(event) {
    event.preventDefault()
    setFeedback(null)

    const validationError = validateSimpleName(newName, {
      label: `${singularLabel} name`,
      maxLength: maxNameLength,
    })
    if (validationError) {
      setCreateError(validationError)
      return
    }

    setIsCreating(true)
    setCreateError('')

    try {
      const created = await apiClient.create(
        activeBusinessId,
        { name: newName.trim() },
        csrfToken,
      )
      setNewName('')
      setArchiveFilter('false')
      setPage(1)
      setReloadTick((tick) => tick + 1)
      setFeedback({
        variant: 'success',
        message: `${singularLabel} "${created.name}" was created.`,
      })
    } catch (error) {
      const fieldError = getApiFieldError(error, 'name')
      setCreateError(fieldError)
      setFeedback({
        variant: 'error',
        message: fieldError
          ? `Could not create ${singularLabel.toLowerCase()}. Check the highlighted field.`
          : getApiErrorMessage(
              error,
              `Unable to create ${singularLabel.toLowerCase()}.`,
            ),
      })
    } finally {
      setIsCreating(false)
    }
  }

  function startEdit(record) {
    setEditingId(record.id)
    setEditingName(record.name)
    setEditError('')
    setFeedback(null)
  }

  function cancelEdit() {
    setEditingId(null)
    setEditingName('')
    setEditError('')
  }

  async function handleSaveEdit(recordId) {
    setFeedback(null)

    const validationError = validateSimpleName(editingName, {
      label: `${singularLabel} name`,
      maxLength: maxNameLength,
    })
    if (validationError) {
      setEditError(validationError)
      return
    }

    setIsSavingEdit(true)
    setEditError('')

    try {
      const updated = await apiClient.update(
        activeBusinessId,
        recordId,
        { name: editingName.trim() },
        csrfToken,
      )
      setEditingId(null)
      setEditingName('')
      setReloadTick((tick) => tick + 1)
      setFeedback({
        variant: 'success',
        message: `${singularLabel} "${updated.name}" was updated.`,
      })
    } catch (error) {
      const fieldError = getApiFieldError(error, 'name')
      setEditError(fieldError)
      setFeedback({
        variant: 'error',
        message: fieldError
          ? `Could not update ${singularLabel.toLowerCase()}. Check the highlighted field.`
          : getApiErrorMessage(
              error,
              `Unable to update ${singularLabel.toLowerCase()}.`,
            ),
      })
    } finally {
      setIsSavingEdit(false)
    }
  }

  async function handleConfirmArchive() {
    if (!archiveTarget) {
      return
    }

    setIsArchiving(true)
    setFeedback(null)

    try {
      await apiClient.archive(activeBusinessId, archiveTarget.id, csrfToken)
      const archivedName = archiveTarget.name
      setArchiveTarget(null)
      if (editingId === archiveTarget.id) {
        cancelEdit()
      }
      if (items.length === 1 && page > 1) {
        setPage((currentPage) => currentPage - 1)
      } else {
        setReloadTick((tick) => tick + 1)
      }
      setFeedback({
        variant: 'success',
        message: `${singularLabel} "${archivedName}" was archived.`,
      })
    } catch (error) {
      setArchiveTarget(null)
      setFeedback({
        variant: 'error',
        message: getApiErrorMessage(
          error,
          `Unable to archive ${singularLabel.toLowerCase()}.`,
        ),
      })
    } finally {
      setIsArchiving(false)
    }
  }

  function handleSearchSubmit(event) {
    event.preventDefault()
    setPage(1)
    setAppliedSearch(searchInput.trim())
  }

  function handleClearSearch() {
    setSearchInput('')
    setAppliedSearch('')
    setPage(1)
  }

  if (!activeBusinessId) {
    return (
      <section className="dashboard-page">
        <section className="dashboard-empty-state" role="status">
          <h2>No business selected</h2>
          <p>
            Join or create a business before managing{' '}
            {pluralLabel.toLowerCase()}.
          </p>
        </section>
      </section>
    )
  }

  return (
    <section
      className="dashboard-page"
      aria-labelledby={`${entityIdPrefix}-page-title`}
    >
      <header className="dashboard-page-heading">
        <p className="dashboard-eyebrow">{eyebrow}</p>
        <h1 id={`${entityIdPrefix}-page-title`}>{title}</h1>
        <p>{description}</p>
      </header>

      <StatusBanner
        message={feedback?.message}
        onDismiss={() => setFeedback(null)}
        variant={feedback?.variant}
      />

      <section
        className="panel-card"
        aria-labelledby={`${entityIdPrefix}-create-title`}
      >
        <h2 className="panel-title" id={`${entityIdPrefix}-create-title`}>
          Add {singularLabel.toLowerCase()}
        </h2>
        <form className="inline-create-form" onSubmit={handleCreateSubmit} noValidate>
          <FormField
            disabled={isCreating}
            error={createError}
            id={`${entityIdPrefix}-new-name`}
            label={`${singularLabel} name`}
            maxLength={maxNameLength}
            name="name"
            onChange={(event) => {
              setNewName(event.target.value)
              if (createError) {
                setCreateError('')
              }
            }}
            placeholder={`Enter ${singularLabel.toLowerCase()} name`}
            required
            value={newName}
          />
          <button
            className="primary-button"
            disabled={isCreating}
            type="submit"
          >
            {isCreating ? 'Saving...' : `Add ${singularLabel.toLowerCase()}`}
          </button>
        </form>
      </section>

      <section className="panel-card">
        <div className="toolbar">
          <form className="toolbar-search" onSubmit={handleSearchSubmit}>
            <label className="sr-only" htmlFor={`${entityIdPrefix}-search`}>
              Search {pluralLabel.toLowerCase()}
            </label>
            <input
              id={`${entityIdPrefix}-search`}
              onChange={(event) => setSearchInput(event.target.value)}
              placeholder={searchPlaceholder}
              type="search"
              value={searchInput}
            />
            <button className="secondary-button" type="submit">
              Search
            </button>
            {(searchInput || appliedSearch) && (
              <button
                className="secondary-button"
                onClick={handleClearSearch}
                type="button"
              >
                Clear
              </button>
            )}
          </form>

          <label className="toolbar-filter" htmlFor={`${entityIdPrefix}-status`}>
            <span>Status</span>
            <select
              id={`${entityIdPrefix}-status`}
              onChange={(event) => {
                setArchiveFilter(event.target.value)
                setPage(1)
                cancelEdit()
              }}
              value={archiveFilter}
            >
              <option value="false">Active</option>
              <option value="true">Archived</option>
            </select>
          </label>
        </div>

        <StatusBanner message={loadError} variant="error" />

        {isLoading ? (
          <p className="loading-state" role="status">
            Loading {pluralLabel.toLowerCase()}...
          </p>
        ) : items.length === 0 ? (
          <div className="table-empty-state" role="status">
            <h3>No {pluralLabel.toLowerCase()} found</h3>
            <p>
              {appliedSearch
                ? `No ${pluralLabel.toLowerCase()} matched "${appliedSearch}".`
                : archiveFilter === 'true'
                  ? `No archived ${pluralLabel.toLowerCase()} yet.`
                  : `Add your first ${singularLabel.toLowerCase()} above.`}
            </p>
          </div>
        ) : (
          <div className="table-scroll">
            <table className="data-table">
              <thead>
                <tr>
                  <th scope="col">Name</th>
                  <th scope="col">Status</th>
                  <th scope="col">Actions</th>
                </tr>
              </thead>
              <tbody>
                {items.map((record) => {
                  const isEditing = editingId === record.id
                  return (
                    <tr key={record.id}>
                      <td>
                        {isEditing ? (
                          <div className="inline-edit-cell">
                            <label
                              className="sr-only"
                              htmlFor={`${entityIdPrefix}-edit-${record.id}`}
                            >
                              Edit {singularLabel.toLowerCase()} name
                            </label>
                            <input
                              aria-invalid={Boolean(editError)}
                              disabled={isSavingEdit}
                              id={`${entityIdPrefix}-edit-${record.id}`}
                              maxLength={maxNameLength}
                              onChange={(event) => {
                                setEditingName(event.target.value)
                                if (editError) {
                                  setEditError('')
                                }
                              }}
                              type="text"
                              value={editingName}
                            />
                            {editError && (
                              <span className="form-field-error">
                                {editError}
                              </span>
                            )}
                          </div>
                        ) : (
                          record.name
                        )}
                      </td>
                      <td>
                        <span
                          className={
                            record.is_archived
                              ? 'status-pill status-pill-archived'
                              : 'status-pill status-pill-active'
                          }
                        >
                          {record.is_archived ? 'Archived' : 'Active'}
                        </span>
                      </td>
                      <td>
                        <div className="table-actions">
                          {isEditing ? (
                            <>
                              <button
                                className="primary-button button-sm"
                                disabled={isSavingEdit}
                                onClick={() => handleSaveEdit(record.id)}
                                type="button"
                              >
                                {isSavingEdit ? 'Saving...' : 'Save'}
                              </button>
                              <button
                                className="secondary-button button-sm"
                                disabled={isSavingEdit}
                                onClick={cancelEdit}
                                type="button"
                              >
                                Cancel
                              </button>
                            </>
                          ) : (
                            <>
                              <button
                                className="secondary-button button-sm"
                                onClick={() => startEdit(record)}
                                type="button"
                              >
                                Edit
                              </button>
                              {isAdmin && !record.is_archived && (
                                <button
                                  className="danger-outline-button button-sm"
                                  onClick={() => setArchiveTarget(record)}
                                  type="button"
                                >
                                  Archive
                                </button>
                              )}
                            </>
                          )}
                        </div>
                      </td>
                    </tr>
                  )
                })}
              </tbody>
            </table>
          </div>
        )}

        <PaginationControls
          count={count}
          hasNext={hasNext}
          hasPrevious={hasPrevious}
          isLoading={isLoading}
          onPageChange={setPage}
          page={page}
        />
      </section>

      <ConfirmDialog
        confirmLabel={`Archive ${singularLabel.toLowerCase()}`}
        isOpen={Boolean(archiveTarget)}
        isSubmitting={isArchiving}
        message={
          archiveTarget
            ? `Archive "${archiveTarget.name}"? Archived ${pluralLabel.toLowerCase()} are hidden from active lists.`
            : ''
        }
        onCancel={() => setArchiveTarget(null)}
        onConfirm={handleConfirmArchive}
        title={`Archive ${singularLabel.toLowerCase()}?`}
      />
    </section>
  )
}
