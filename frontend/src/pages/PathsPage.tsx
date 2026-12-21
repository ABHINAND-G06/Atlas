// Learning Path index: longer goals built from Topics.

import { useQuery } from '@tanstack/react-query'
import { ArrowRight, Plus, Route } from 'lucide-react'
import { useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'

import { PageHeader } from '../components/AppShell'
import { PathFormModal } from '../components/PathFormModal'
import {
  Badge,
  Button,
  EmptyState,
  ProgressBar,
  Segmented,
  Skeleton,
} from '../components/ui'
import { api } from '../lib/api'
import type { LearningPath } from '../lib/types'
import { cn, errorMessage, pluralize, relativeTime } from '../lib/utils'

type StatusFilter = 'all' | 'active' | 'paused' | 'completed'

const STATUS_TONES: Record<string, 'mint' | 'brass' | 'sky' | 'neutral'> = {
  active: 'mint',
  paused: 'brass',
  completed: 'sky',
  archived: 'neutral',
}

function PathCard({ path }: { path: LearningPath }) {
  return (
    <Link
      to={`/paths/${path.learning_path_id}`}
      className="group flex flex-col rounded-2xl border border-line bg-surface/50 p-4 transition-[border-color,transform,background-color] duration-150 hover:-translate-y-0.5 hover:border-line-strong hover:bg-surface focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-brass/50"
    >
      <div className="flex items-start justify-between gap-3">
        <div className="min-w-0">
          <h2 className="truncate text-[15px] font-semibold tracking-[-0.01em] text-paper group-hover:text-brass-strong">
            {path.name}
          </h2>
          <p className="mt-1 line-clamp-2 min-h-10 text-[12px] leading-5 text-muted">
            {path.description ?? 'No description yet.'}
          </p>
        </div>
        <Badge tone={STATUS_TONES[path.status] ?? 'neutral'}>{path.status}</Badge>
      </div>
      <div className="mt-4">
        <div className="flex items-center justify-between gap-3 text-[11px]">
          <span className="text-faint">{path.topic_count} {pluralize(path.topic_count, 'Topic')}</span>
          <span className="font-medium tabular-nums text-muted">{path.progress_percent === null ? 'No progress yet' : `${path.progress_percent}%`}</span>
        </div>
        <ProgressBar value={path.progress_percent} label={`${path.name} progress`} className="mt-1.5" />
      </div>
      <div className="mt-3 flex items-center justify-between border-t border-line/70 pt-3 text-[10px] text-faint">
        <span>Updated {relativeTime(path.updated_at)}</span>
        <ArrowRight className="size-3.5 transition-transform duration-150 group-hover:translate-x-0.5" aria-hidden="true" />
      </div>
    </Link>
  )
}

export function PathsPage() {
  const navigate = useNavigate()
  const [status, setStatus] = useState<StatusFilter>('all')
  const [createOpen, setCreateOpen] = useState(false)

  const paths = useQuery({
    queryKey: ['paths', 'list', status],
    queryFn: () =>
      api.paths.list({
        page_size: 100,
        status: status === 'all' ? undefined : status,
      }),
  })
  const topics = useQuery({
    queryKey: ['topics', 'list', 'active'],
    queryFn: () => api.topics.list({ page_size: 100, status: 'active' }),
  })

  const items = paths.data?.data ?? []
  const activeCount = items.filter((path) => path.status === 'active').length

  return (
    <div>
      <PageHeader
        title="Learning paths"
        description="Longer goals made from several Topics. Progress is derived from real Topic work, never stored twice."
        actions={
          <Button variant="primary" onClick={() => setCreateOpen(true)}>
            <Plus className="size-4" aria-hidden="true" /> New path
          </Button>
        }
      />

      <div className="mb-4 flex flex-wrap items-center justify-between gap-3">
        <Segmented
          value={status}
          onChange={setStatus}
          label="Filter Learning Paths"
          options={[
            { value: 'all', label: 'All' },
            { value: 'active', label: 'Active' },
            { value: 'paused', label: 'Paused' },
            { value: 'completed', label: 'Completed' },
          ]}
        />
        <p className="text-[11px] text-faint">
          {items.length} {pluralize(items.length, 'path')} · {activeCount} active
        </p>
      </div>

      {paths.isLoading ? (
        <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-3">
          {Array.from({ length: 6 }).map((_, index) => (
            <Skeleton key={index} className="h-44" />
          ))}
        </div>
      ) : paths.error ? (
        <div className="rounded-xl border border-rose/25 bg-rose/5 p-5 text-[13px] text-rose">
          {errorMessage(paths.error)}
        </div>
      ) : items.length ? (
        <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-3">
          {items.map((path) => (
            <PathCard key={path.learning_path_id} path={path} />
          ))}
        </div>
      ) : (
        <EmptyState
          icon={<Route className="size-5" />}
          title={status === 'all' ? 'No Learning Paths yet' : `No ${status} paths`}
          description="A path keeps a larger goal visible across several Topics and shows one derived progress value."
          action={
            <Button variant="primary" onClick={() => setCreateOpen(true)}>
              <Plus className="size-4" aria-hidden="true" /> Create a Learning Path
            </Button>
          }
        />
      )}

      <div className={cn('mt-8 grid gap-4 rounded-2xl border border-line bg-surface/35 p-4 sm:grid-cols-3', !items.length && 'hidden')}>
        {[
          ['Active', 'Path progress follows its Topics.'],
          ['Paused', 'Keep the path without asking for attention.'],
          ['Completed', 'The goal is done. Topics stay available.'],
        ].map(([label, detail]) => (
          <div key={label}>
            <p className="text-[11px] font-medium text-paper">{label}</p>
            <p className="mt-1 text-[11px] leading-5 text-faint">{detail}</p>
          </div>
        ))}
      </div>

      {createOpen ? (
        <PathFormModal
          topics={topics.data?.data ?? []}
          onClose={() => setCreateOpen(false)}
          onSaved={(saved) => {
            setCreateOpen(false)
            navigate(`/paths/${saved.learning_path_id}`)
          }}
        />
      ) : null}
    </div>
  )
}
