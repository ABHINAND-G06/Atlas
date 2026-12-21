// Projects: pieces of work that use several Topics.

import { useQuery } from '@tanstack/react-query'
import { ArrowRight, FolderKanban, Plus, Search } from 'lucide-react'
import { useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'

import { PageHeader } from '../components/AppShell'
import { ProjectFormModal } from '../components/ProjectFormModal'
import { Badge, Button, EmptyState, Input, Segmented, Skeleton } from '../components/ui'
import { api } from '../lib/api'
import type { Project } from '../lib/types'
import { cn, errorMessage, pluralize, relativeTime } from '../lib/utils'

type ProjectView = 'all' | 'planning' | 'active' | 'completed' | 'archived'

const STATUS_TONES: Record<string, 'sky' | 'mint' | 'brass' | 'neutral'> = {
  planning: 'sky',
  active: 'mint',
  completed: 'brass',
  archived: 'neutral',
}

function ProjectCard({ project }: { project: Project }) {
  return (
    <Link
      to={`/projects/${project.project_id}`}
      className="group flex flex-col rounded-2xl border border-line bg-surface/50 p-4 transition-[border-color,transform,background-color] duration-150 hover:-translate-y-0.5 hover:border-line-strong hover:bg-surface focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-brass/50"
    >
      <div className="flex items-start justify-between gap-3">
        <div className="min-w-0">
          <h2 className="truncate text-[15px] font-semibold tracking-[-0.01em] text-paper group-hover:text-brass-strong">
            {project.name}
          </h2>
          <p className="mt-1 line-clamp-2 min-h-10 text-[12px] leading-5 text-muted">
            {project.description ?? 'No description yet.'}
          </p>
        </div>
        <Badge tone={STATUS_TONES[project.status] ?? 'neutral'}>{project.status}</Badge>
      </div>
      <div className="mt-4 flex flex-wrap gap-1.5">
        {project.topics.length ? (
          project.topics.slice(0, 4).map((topic) => (
            <span
              key={topic.topic_id}
              className="truncate rounded border border-line px-1.5 py-0.5 text-[10px] text-muted"
            >
              {topic.name}
            </span>
          ))
        ) : (
          <span className="text-[10px] text-faint">No Topics linked</span>
        )}
        {project.topics.length > 4 ? (
          <span className="text-[10px] text-faint">+{project.topics.length - 4}</span>
        ) : null}
      </div>
      <div className="mt-3 flex items-center justify-between border-t border-line/70 pt-3 text-[10px] text-faint">
        <span>
          {project.topics.length} {pluralize(project.topics.length, 'Topic')} · Updated{' '}
          {relativeTime(project.updated_at)}
        </span>
        <ArrowRight className="size-3.5 transition-transform duration-150 group-hover:translate-x-0.5" aria-hidden="true" />
      </div>
    </Link>
  )
}

export function ProjectsPage() {
  const navigate = useNavigate()
  const [view, setView] = useState<ProjectView>('all')
  const [search, setSearch] = useState('')
  const [createOpen, setCreateOpen] = useState(false)

  const projects = useQuery({
    queryKey: ['projects', 'list', view, search],
    queryFn: () =>
      api.projects.list({
        page_size: 100,
        status: view === 'all' ? undefined : view,
        q: search || undefined,
      }),
  })
  const topics = useQuery({
    queryKey: ['topics', 'list', 'all'],
    queryFn: () => api.topics.list({ page_size: 100 }),
  })

  const items = projects.data?.data ?? []
  const active = items.filter((project) => project.status === 'active').length

  return (
    <div>
      <PageHeader
        title="Projects"
        description="Apply your Topics to a real piece of work. A Project organizes effort; it does not add Topic progress."
        actions={
          <Button variant="primary" onClick={() => setCreateOpen(true)}>
            <Plus className="size-4" aria-hidden="true" /> New project
          </Button>
        }
      />

      <div className="mb-4 flex flex-col gap-3 rounded-2xl border border-line bg-surface/40 p-3 lg:flex-row lg:items-center">
        <Segmented
          value={view}
          onChange={setView}
          label="Filter Projects"
          options={[
            { value: 'all', label: 'All' },
            { value: 'planning', label: 'Planning' },
            { value: 'active', label: 'Active' },
            { value: 'completed', label: 'Completed' },
            { value: 'archived', label: 'Archived' },
          ]}
        />
        <div className="relative flex-1">
          <Search
            className="pointer-events-none absolute left-3 top-1/2 size-3.5 -translate-y-1/2 text-faint"
            aria-hidden="true"
          />
          <Input
            value={search}
            onChange={(event) => setSearch(event.target.value)}
            placeholder="Search projects"
            aria-label="Search Projects"
            className="h-9 pl-8 text-[12px]"
          />
        </div>
        <p className="shrink-0 text-[11px] text-faint">
          {items.length} {pluralize(items.length, 'project')} · {active} active
        </p>
      </div>

      {projects.isLoading ? (
        <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-3">
          {Array.from({ length: 6 }).map((_, index) => (
            <Skeleton key={index} className="h-40" />
          ))}
        </div>
      ) : projects.error ? (
        <div className="rounded-xl border border-rose/25 bg-rose/5 p-5 text-[13px] text-rose">
          {errorMessage(projects.error)}
        </div>
      ) : items.length ? (
        <div className={cn('grid gap-4 md:grid-cols-2 xl:grid-cols-3')}>
          {items.map((project) => (
            <ProjectCard key={project.project_id} project={project} />
          ))}
        </div>
      ) : (
        <EmptyState
          icon={<FolderKanban className="size-5" />}
          title={search ? 'No Projects match this search' : 'No Projects yet'}
          description="Use a Project when several Topics serve one concrete result, such as an app, a report or a portfolio piece."
          action={
            <Button variant="primary" onClick={() => setCreateOpen(true)}>
              <Plus className="size-4" aria-hidden="true" /> Create a Project
            </Button>
          }
        />
      )}

      <p className="mt-4 flex items-center gap-1.5 text-[11px] text-faint">
        <ArrowRight className="size-3.5 text-brass" aria-hidden="true" />
        Deleting a Project removes the grouping only. Every Topic and its history remain.
      </p>

      {createOpen ? (
        <ProjectFormModal
          topics={topics.data?.data ?? []}
          onClose={() => setCreateOpen(false)}
          onSaved={(project) => {
            setCreateOpen(false)
            navigate(`/projects/${project.project_id}`)
          }}
        />
      ) : null}
    </div>
  )
}
