import {
  useCallback,
  useEffect,
  useMemo,
  useRef,
  useState,
} from 'react'
import { ApiError } from '../services/api.js'
import {
  getCurrentSession,
  loginWithPassword,
  logoutCurrentSession,
} from '../services/auth.js'
import { AuthContext } from './auth-context.js'

function sessionFromResponse(response) {
  return {
    user: response.user,
    memberships: response.memberships,
    activeBusinessId: response.memberships[0]?.business_id ?? null,
    csrfToken: response.csrf_token,
    isLoading: false,
    verificationError: false,
  }
}

const anonymousSession = {
  user: null,
  memberships: [],
  activeBusinessId: null,
  csrfToken: null,
  isLoading: false,
  verificationError: false,
}

export function AuthProvider({ children }) {
  const [session, setSession] = useState({
    ...anonymousSession,
    isLoading: true,
  })
  const requestVersion = useRef(0)

  useEffect(() => {
    const requestId = requestVersion.current
    let isActive = true

    getCurrentSession()
      .then((response) => {
        if (isActive && requestId === requestVersion.current) {
          setSession(sessionFromResponse(response))
        }
      })
      .catch((error) => {
        if (!isActive || requestId !== requestVersion.current) {
          return
        }

        if (
          error instanceof ApiError &&
          (error.status === 401 || error.status === 403)
        ) {
          setSession(anonymousSession)
          return
        }

        setSession({
          ...anonymousSession,
          verificationError: true,
        })
      })

    return () => {
      isActive = false
    }
  }, [])

  const signIn = useCallback(async (credentials) => {
    const response = await loginWithPassword(credentials)
    requestVersion.current += 1
    setSession(sessionFromResponse(response))
    return response
  }, [])

  const signOut = useCallback(async () => {
    if (!session.csrfToken) {
      throw new Error('A CSRF token is unavailable. Refresh your session and try again.')
    }

    await logoutCurrentSession(session.csrfToken)
    requestVersion.current += 1
    setSession(anonymousSession)
  }, [session.csrfToken])

  const selectBusiness = useCallback((businessId) => {
    setSession((currentSession) => {
      const membership = currentSession.memberships.find(
        (candidate) => String(candidate.business_id) === String(businessId),
      )
      if (!membership) {
        return currentSession
      }

      return {
        ...currentSession,
        activeBusinessId: membership.business_id,
      }
    })
  }, [])

  const activeMembership =
    session.memberships.find(
      (membership) => membership.business_id === session.activeBusinessId,
    ) ?? null

  const value = useMemo(
    () => ({
      ...session,
      activeMembership,
      signIn,
      signOut,
      selectBusiness,
    }),
    [activeMembership, session, signIn, signOut, selectBusiness],
  )

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>
}
