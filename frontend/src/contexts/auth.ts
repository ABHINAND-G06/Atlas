// Shared authentication context and hook.
//
// The provider lives in AuthContext.tsx so Fast Refresh can replace it without
// also replacing this non-component module.

import { createContext, useContext } from 'react'

import type { User } from '../lib/types'

export interface AuthValue {
  user: User | null
  loading: boolean
  error: unknown
  refresh: () => Promise<unknown>
  signedOut: () => void
}

export const AuthContext = createContext<AuthValue | null>(null)

export function useAuth(): AuthValue {
  const value = useContext(AuthContext)
  if (!value) throw new Error('useAuth must run inside AuthProvider')
  return value
}
