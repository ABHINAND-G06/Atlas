// Authenticated application shell and navigation.

import {
  FolderKanban,
  LayoutDashboard,
  LibraryBig,
  ListChecks,
  Menu,
  MessageCircle,
  Route,
  Settings,
  Sparkles,
  Timer,
  Waypoints,
  X,
} from 'lucide-react'
import { useState, type ReactNode } from 'react'
import { NavLink, Outlet } from 'react-router-dom'

import { useAuth } from '../contexts/auth'
import { cn, initials, timezoneLabel } from '../lib/utils'
import { Badge, IconButton } from './ui'

export function AtlasMark({ className }: { className?: string }) {
  return (
    <svg
      viewBox="0 0 32 32"
      fill="none"
      aria-hidden="true"
      className={cn('size-7', className)}
    >
      <path d="M5 24.5 16 6l11 18.5" stroke="currentColor" strokeWidth="2.2" strokeLinecap="round" strokeLinejoin="round" />
      <path d="M9.5 20h13" stroke="currentColor" strokeWidth="2.2" strokeLinecap="round" />
      <circle cx="16" cy="6" r="2.4" fill="currentColor" />
    </svg>
  )
}

const NAV_GROUPS: Array<{
  label: string
  items: Array<{ to: string; label: string; icon: typeof LayoutDashboard; end?: boolean }>
}> = [
  {
    label: 'Learn',
    items: [
      { to: '/', label: 'Dashboard', icon: LayoutDashboard, end: true },
      { to: '/topics', label: 'Topics', icon: Waypoints },
      { to: '/paths', label: 'Learning paths', icon: Route },
      { to: '/resources', label: 'Resources', icon: LibraryBig },
    ],
  },
  {
    label: 'Practice',
    items: [
      { to: '/sessions', label: 'Sessions', icon: Timer },
      { to: '/tasks', label: 'Tasks', icon: ListChecks },
      { to: '/projects', label: 'Projects', icon: FolderKanban },
    ],
  },
  {
    label: 'Support',
    items: [
      { to: '/mentor', label: 'AI Mentor', icon: MessageCircle },
      { to: '/settings', label: 'Settings', icon: Settings },
    ],
  },
]

function NavItems({ onNavigate }: { onNavigate?: () => void }) {
  return (
    <nav aria-label="Main navigation" className="flex-1 space-y-6 px-3 py-4">
      {NAV_GROUPS.map((group) => (
        <div key={group.label}>
          <p className="mb-2 px-2.5 text-[10px] font-semibold uppercase tracking-[0.16em] text-faint">
            {group.label}
          </p>
          <ul className="space-y-0.5">
            {group.items.map((item) => {
              const Icon = item.icon
              return (
                <li key={item.to}>
                  <NavLink
                    to={item.to}
                    end={item.end}
                    onClick={onNavigate}
                    className={({ isActive }) =>
                      cn(
                        'group flex h-9 items-center gap-2.5 rounded-lg px-2.5 text-[13px] font-medium transition-colors duration-150',
                        'focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-brass/45',
                        isActive
                          ? 'bg-brass/10 text-brass-strong'
                          : 'text-muted hover:bg-raised hover:text-paper',
                      )
                    }
                  >
                    {({ isActive }) => (
                      <>
                        <Icon
                          className={cn(
                            'size-4 shrink-0 transition-colors',
                            isActive ? 'text-brass' : 'text-faint group-hover:text-muted',
                          )}
                          strokeWidth={1.8}
                          aria-hidden="true"
                        />
                        <span className="truncate">{item.label}</span>
                        {item.to === '/mentor' ? (
                          <Badge tone="quiet" className="ml-auto px-1 text-[9px] uppercase tracking-wider">
                            Advisory
                          </Badge>
                        ) : null}
                      </>
                    )}
                  </NavLink>
                </li>
              )
            })}
          </ul>
        </div>
      ))}
    </nav>
  )
}

function SidebarFooter() {
  const { user } = useAuth()
  if (!user) return null
  return (
    <div className="border-t border-line px-3 py-3">
      <NavLink
        to="/settings"
        className="flex items-center gap-2.5 rounded-lg px-1.5 py-1.5 transition-colors hover:bg-raised focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-brass/45"
      >
        <span className="flex size-8 items-center justify-center rounded-full border border-brass/25 bg-brass/10 text-[11px] font-semibold text-brass-strong">
          {initials(user.display_name)}
        </span>
        <span className="min-w-0 flex-1">
          <span className="block truncate text-[13px] font-medium text-paper">{user.display_name}</span>
          <span className="block truncate text-[11px] text-faint">{timezoneLabel(user.timezone)}</span>
        </span>
      </NavLink>
    </div>
  )
}

function Sidebar({ onNavigate }: { onNavigate?: () => void }) {
  return (
    <>
      <div className="flex h-14 items-center gap-2.5 px-5">
        <span className="text-brass">
          <AtlasMark />
        </span>
        <div className="leading-none">
          <p className="text-[15px] font-semibold tracking-[-0.01em] text-paper">Atlas</p>
          <p className="mt-1 text-[10px] tracking-[0.03em] text-faint">Always know what to learn next.</p>
        </div>
      </div>
      <div className="mx-3 h-px bg-line" />
      <NavItems onNavigate={onNavigate} />
      <div className="mx-5 mb-3 rounded-lg border border-line/80 bg-canvas/40 px-3 py-2.5">
        <p className="flex items-center gap-1.5 text-[11px] font-medium text-muted">
          <Sparkles className="size-3 text-brass" aria-hidden="true" />
          Human control
        </p>
        <p className="mt-1 text-[11px] leading-4 text-faint">
          Suggestions stay separate from your saved learning.
        </p>
      </div>
      <SidebarFooter />
    </>
  )
}

export function AppShell() {
  const [mobileOpen, setMobileOpen] = useState(false)

  return (
    <div className="min-h-dvh bg-canvas lg:grid lg:grid-cols-[252px_minmax(0,1fr)]">
      <aside className="sticky top-0 hidden h-dvh flex-col border-r border-line bg-surface/60 lg:flex">
        <Sidebar />
      </aside>

      <div className="flex min-h-dvh min-w-0 flex-col">
        <header className="sticky top-0 z-30 flex h-14 items-center justify-between border-b border-line bg-canvas/90 px-4 backdrop-blur-sm lg:hidden">
          <div className="flex items-center gap-2.5">
            <IconButton label="Open navigation" onClick={() => setMobileOpen(true)}>
              <Menu className="size-4.5" aria-hidden="true" />
            </IconButton>
            <span className="flex items-center gap-2 text-brass">
              <AtlasMark className="size-6" />
              <span className="text-sm font-semibold text-paper">Atlas</span>
            </span>
          </div>
          <Badge tone="brass">Advisory AI</Badge>
        </header>

        <main className="min-w-0 flex-1">
          <div className="mx-auto w-full max-w-[1240px] px-4 py-6 sm:px-6 lg:px-9 lg:py-8">
            <Outlet />
          </div>
        </main>
      </div>

      {mobileOpen ? (
        <div className="fixed inset-0 z-40 lg:hidden">
          <button
            type="button"
            aria-label="Close navigation"
            className="absolute inset-0 bg-black/65 backdrop-blur-[2px]"
            onClick={() => setMobileOpen(false)}
          />
          <div className="relative flex h-dvh w-[280px] max-w-[85vw] flex-col border-r border-line bg-surface shadow-2xl">
            <div className="absolute right-3 top-3 z-10">
              <IconButton label="Close navigation" onClick={() => setMobileOpen(false)}>
                <X className="size-4.5" aria-hidden="true" />
              </IconButton>
            </div>
            <Sidebar onNavigate={() => setMobileOpen(false)} />
          </div>
        </div>
      ) : null}
    </div>
  )
}

export function PageHeader({
  title,
  description,
  actions,
}: {
  title: string
  description?: string
  actions?: ReactNode
}) {
  return (
    <div className="mb-7 flex flex-col gap-3 sm:flex-row sm:items-end sm:justify-between">
      <div className="space-y-1.5">
        <h1 className="text-[26px] font-semibold leading-tight tracking-[-0.025em] text-paper sm:text-[30px]">
          {title}
        </h1>
        {description ? (
          <p className="max-w-2xl text-[13px] leading-6 text-muted">{description}</p>
        ) : null}
      </div>
      {actions ? <div className="flex shrink-0 flex-wrap items-center gap-2">{actions}</div> : null}
    </div>
  )
}

export function SectionHeading({
  title,
  aside,
  className,
}: {
  title: string
  aside?: ReactNode
  className?: string
}) {
  return (
    <div className={cn('mb-3 flex items-center justify-between gap-3', className)}>
      <h2 className="flex items-center gap-2 text-[13px] font-semibold text-paper">
        {title}
      </h2>
      {aside}
    </div>
  )
}
