// Authentication state for the Atlas web client.

import { useQuery, useQueryClient } from '@tanstack/react-query'
import { useMemo, type ReactNode } from 'react'

import { api } from '../lib/api'
import { AuthContext, type AuthValue } from './auth'

export function AuthProvider({ children }: { children: ReactNode }) {
  const queryClient = useQueryClient()
  const query = useQuery({
    queryKey: ['me'],
    queryFn: api.auth.me,
    retry: false,
    staleTime: 30_000,
  })

  const value = useMemo<AuthValue>(
    () => ({
      user: query.data ?? null,
      loading: query.isLoading,
      error: query.error,
      refresh: query.refetch,
      signedOut: () => {
        queryClient.clear()
      },
    }),
    [query.data, query.isLoading, query.error, query.refetch, queryClient],
  )

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>
}
