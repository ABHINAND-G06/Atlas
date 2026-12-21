// Atlas web application: routing, authentication gates and app chrome.

import { useEffect, type ReactNode } from 'react'
import { BrowserRouter, Navigate, Outlet, Route, Routes, useLocation } from 'react-router-dom'

import { AppShell, AtlasMark } from './components/AppShell'
import { Button, ButtonLink } from './components/ui'
import { AuthProvider } from './contexts/AuthContext'
import { useAuth } from './contexts/auth'
import { ApiError } from './lib/api'
import { errorMessage } from './lib/utils'
import { AuthPage } from './pages/AuthPage'
import { DashboardPage } from './pages/DashboardPage'
import { MentorPage } from './pages/MentorPage'
import { OnboardingPage } from './pages/OnboardingPage'
import { PathDetailPage } from './pages/PathDetailPage'
import { PathsPage } from './pages/PathsPage'
import { ProjectDetailPage } from './pages/ProjectDetailPage'
import { ProjectsPage } from './pages/ProjectsPage'
import { ResourcesPage } from './pages/ResourcesPage'
import { SessionCompletePage, SessionsPage } from './pages/SessionsPage'
import { SettingsPage } from './pages/SettingsPage'
import { TasksPage } from './pages/TasksPage'
import { TopicsPage } from './pages/TopicsPage'

function AppLoading() {
  return (
    <div className="flex min-h-dvh flex-col items-center justify-center gap-4 bg-canvas px-6">
      <div className="flex items-center gap-2.5 text-brass">
        <AtlasMark className="size-9 animate-pulse" />
        <span className="text-[17px] font-semibold text-paper">Atlas</span>
      </div>
      <p className="text-[12px] text-faint">Loading your learning workspace…</p>
    </div>
  )
}

function BootError({ error, onRetry }: { error: unknown; onRetry: () => void }) {
  return (
    <div className="flex min-h-dvh items-center justify-center bg-canvas px-5">
      <div className="w-full max-w-md rounded-2xl border border-rose/25 bg-surface/60 p-6">
        <h1 className="text-[19px] font-semibold text-paper">Atlas cannot load the workspace.</h1>
        <p className="mt-2 text-[13px] leading-6 text-muted">{errorMessage(error)}</p>
        <p className="mt-2 text-[11px] leading-5 text-faint">
          Confirm that the API is running and that this browser can reach it.
        </p>
        <Button className="mt-4" variant="primary" onClick={onRetry}>
          Try again
        </Button>
      </div>
    </div>
  )
}

function PublicOnly({ children }: { children: ReactNode }) {
  const { user, loading, error, refresh } = useAuth()
  if (loading) return <AppLoading />
  if (error && !(error instanceof ApiError && error.status === 401)) {
    return <BootError error={error} onRetry={() => void refresh()} />
  }
  if (user) {
    return <Navigate to={user.onboarding_completed_at ? '/' : '/onboarding'} replace />
  }
  return <>{children}</>
}

function RequireUser({ children }: { children: ReactNode }) {
  const { user, loading, error, refresh } = useAuth()
  if (loading) return <AppLoading />
  if (error && !(error instanceof ApiError && error.status === 401)) {
    return <BootError error={error} onRetry={() => void refresh()} />
  }
  if (!user) {
    return <Navigate to="/login" replace state={{ from: window.location.pathname }} />
  }
  return <>{children}</>
}

function RequireCompletedUser() {
  const { user, loading, error, refresh } = useAuth()
  if (loading) return <AppLoading />
  if (error && !(error instanceof ApiError && error.status === 401)) {
    return <BootError error={error} onRetry={() => void refresh()} />
  }
  if (!user) {
    return <Navigate to="/login" replace state={{ from: window.location.pathname }} />
  }
  if (!user.onboarding_completed_at) {
    return <Navigate to="/onboarding" replace />
  }
  return <Outlet />
}

function ScrollToTop() {
  const { pathname } = useLocation()
  useEffect(() => {
    window.scrollTo(0, 0)
  }, [pathname])
  return null
}

function NotFoundPage() {
  return (
    <div className="flex min-h-[60vh] flex-col items-center justify-center px-5 text-center">
      <p className="text-[10px] font-medium uppercase tracking-[0.18em] text-brass">Not found</p>
      <h1 className="mt-2 text-[30px] font-semibold tracking-[-0.035em] text-paper">
        This page is not part of the atlas.
      </h1>
      <p className="mt-2 max-w-md text-[13px] leading-6 text-muted">
        The address may be old or mistyped. Return to the Dashboard and continue from your saved
        learning context.
      </p>
      <div className="mt-5 flex gap-2">
        <ButtonLink to="/" variant="primary">
          Open Dashboard
        </ButtonLink>
        <ButtonLink to="/topics">Browse Topics</ButtonLink>
      </div>
    </div>
  )
}

export default function App() {
  return (
    <BrowserRouter>
      <AuthProvider>
        <ScrollToTop />
        <Routes>
          <Route
            path="/login"
            element={
              <PublicOnly>
                <AuthPage />
              </PublicOnly>
            }
          />
          <Route
            path="/onboarding"
            element={
              <RequireUser>
                <OnboardingPage />
              </RequireUser>
            }
          />
          <Route element={<RequireCompletedUser />}>
            <Route element={<AppShell />}>
              <Route index element={<DashboardPage />} />
              <Route path="topics" element={<TopicsPage />} />
              <Route path="topics/:topicId" element={<TopicsPage />} />
              <Route path="paths" element={<PathsPage />} />
              <Route path="paths/:pathId" element={<PathDetailPage />} />
              <Route path="resources" element={<ResourcesPage />} />
              <Route path="sessions" element={<SessionsPage />} />
              <Route path="sessions/:sessionId" element={<SessionCompletePage />} />
              <Route path="tasks" element={<TasksPage />} />
              <Route path="projects" element={<ProjectsPage />} />
              <Route path="projects/:projectId" element={<ProjectDetailPage />} />
              <Route path="mentor" element={<MentorPage />} />
              <Route path="settings" element={<SettingsPage />} />
              <Route path="*" element={<NotFoundPage />} />
            </Route>
          </Route>
        </Routes>
      </AuthProvider>
    </BrowserRouter>
  )
}
