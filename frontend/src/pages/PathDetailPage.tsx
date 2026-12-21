// One Learning Path with derived progress and Topic membership.

import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { ArrowLeft, Plus, Route, Trash2, X } from 'lucide-react'
import { useState } from 'react'
import { Link, useNavigate, useParams } from 'react-router-dom'
import { toast } from 'sonner'

import { PageHeader, SectionHeading } from '../components/AppShell'
import { PathFormModal } from '../components/PathFormModal'
import { TopicMultiSelect } from '../components/TopicSelect'
import {
  Badge,
  Button,
  ConfirmDialog,
  EmptyState,
  Modal,
  ProgressBar,
  Skeleton,
} from '../components/ui'
import { api } from '../lib/api'
import { errorMessage, pluralize, relativeTime } from '../lib/utils'

function AddTopicsModal({
  pathId,
  existing,
  onClose,
}: {
  pathId: string
  existing: string[]
  onClose: () => void
}) {
  const queryClient = useQueryClient()
  const [selected, setSelected] = useState<string[]>([])
  const [error, setError] = useState('')
  const topics = useQuery({
    queryKey: ['topics', 'list', 'active'],
    queryFn: () => api.topics.list({ page_size: 100, status: 'active' }),
  })
  const available = (topics.data?.data ?? []).filter((topic) => !existing.includes(topic.topic_id))

  const save = useMutation({
    mutationFn: () => api.paths.replaceTopics(pathId, [...existing, ...selected]),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['paths'] })
      queryClient.invalidateQueries({ queryKey: ['progress'] })
      queryClient.invalidateQueries({ queryKey: ['dashboard'] })
      toast.success('Topics added to the path.')
      onClose()
    },
    onError: (cause) => setError(errorMessage(cause)),
  })

  return (
    <Modal
      open
      onOpenChange={(open) => {
        if (!open) onClose()
      }}
      title="Add Topics to this path"
      description="A path can hold as many Topics as the goal needs."
      size="sm"
      footer={
        <>
          <Button onClick={onClose} disabled={save.isPending}>
            Cancel
          </Button>
          <Button
            variant="primary"
            loading={save.isPending}
            disabled={!selected.length}
            onClick={() => save.mutate()}
          >
            Add {selected.length || ''} {pluralize(selected.length, 'Topic')}
          </Button>
        </>
      }
    >
      {topics.isLoading ? (
        <Skeleton className="h-40" />
      ) : available.length ? (
        <TopicMultiSelect
          topics={available}
          value={selected}
          onChange={setSelected}
          label="Available Topics"
          hint="Select one or more Topics."
          emptyText="Every active Topic is already in this path."
        />
      ) : (
        <p className="text-[13px] leading-6 text-muted">
          Every active Topic is already in this path. Create another Topic first.
        </p>
      )}
      {error ? <p className="mt-3 text-[12px] leading-5 text-rose">{error}</p> : null}
    </Modal>
  )
}

export function PathDetailPage() {
  const { pathId } = useParams()
  const navigate = useNavigate()
  const queryClient = useQueryClient()
  const [editOpen, setEditOpen] = useState(false)
  const [addTopicsOpen, setAddTopicsOpen] = useState(false)
  const [deleteOpen, setDeleteOpen] = useState(false)

  const path = useQuery({
    queryKey: ['paths', pathId],
    queryFn: () => api.paths.get(pathId!),
    enabled: Boolean(pathId),
  })
  const progress = useQuery({
    queryKey: ['progress', 'path', pathId],
    queryFn: () => api.paths.progress(pathId!),
    enabled: Boolean(pathId),
  })
  const topics = useQuery({
    queryKey: ['topics', 'list', 'active'],
    queryFn: () => api.topics.list({ page_size: 100, status: 'active' }),
  })

  const removeTopic = useMutation({
    mutationFn: (topicId: string) => api.paths.removeTopic(pathId!, topicId),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['paths'] })
      queryClient.invalidateQueries({ queryKey: ['progress'] })
      queryClient.invalidateQueries({ queryKey: ['dashboard'] })
      toast.success('Topic removed from the path. The Topic remains in your library.')
    },
    onError: (cause) => toast.error(errorMessage(cause)),
  })

  const remove = useMutation({
    mutationFn: () => api.paths.remove(pathId!),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['paths'] })
      queryClient.invalidateQueries({ queryKey: ['dashboard'] })
      toast.success('Learning Path deleted. Its Topics remain.')
      navigate('/paths')
    },
    onError: (cause) => toast.error(errorMessage(cause)),
  })

  if (path.isLoading) {
    return (
      <div className="space-y-4">
        <Skeleton className="h-10 w-64" />
        <Skeleton className="h-48" />
        <Skeleton className="h-64" />
      </div>
    )
  }

  if (path.error || !path.data) {
    return (
      <div className="rounded-2xl border border-rose/25 bg-rose/5 p-6">
        <h1 className="text-[18px] font-semibold text-paper">This Learning Path did not load.</h1>
        <p className="mt-1 text-[13px] leading-6 text-muted">{errorMessage(path.error)}</p>
        <Link to="/paths" className="mt-4 inline-block">
          <Button>Back to paths</Button>
        </Link>
      </div>
    )
  }

  const data = path.data
  const derived = progress.data
  const existingIds = data.topics.map((topic) => topic.topic_id)

  return (
    <div>
      <Link
        to="/paths"
        className="mb-4 inline-flex items-center gap-1.5 text-[12px] text-faint transition-colors hover:text-paper focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-brass/50"
      >
        <ArrowLeft className="size-3.5" aria-hidden="true" /> All paths
      </Link>

      <PageHeader
        title={data.name}
        description={data.description ?? 'No description yet. Edit the path to state the outcome it serves.'}
        actions={
          <>
            <Button size="sm" onClick={() => setAddTopicsOpen(true)}>
              <Plus className="size-3.5" aria-hidden="true" /> Add Topics
            </Button>
            <Button size="sm" onClick={() => setEditOpen(true)}>
              Edit
            </Button>
            <Button size="sm" variant="danger" onClick={() => setDeleteOpen(true)}>
              <Trash2 className="size-3.5" aria-hidden="true" /> Delete
            </Button>
          </>
        }
      />

      <div className="grid gap-4 lg:grid-cols-[1.3fr_1fr]">
        <section className="rounded-2xl border border-line bg-surface/50 p-5">
          <div className="flex flex-wrap items-start justify-between gap-3">
            <div>
              <Badge tone={data.status === 'active' ? 'mint' : data.status === 'completed' ? 'sky' : 'neutral'}>
                {data.status}
              </Badge>
              <p className="mt-4 text-[44px] font-semibold leading-none tracking-[-0.05em] text-paper tabular-nums">
                {derived?.progress_percent === null || derived?.progress_percent === undefined
                  ? '—'
                  : `${derived.progress_percent}%`}
              </p>
              <p className="mt-2 text-[12px] text-faint">derived from {data.topic_count} {pluralize(data.topic_count, 'Topic')}</p>
            </div>
            <div className="flex items-center gap-2 text-[11px] text-faint">
              <Route className="size-3.5" aria-hidden="true" />
              Updated {relativeTime(data.updated_at)}
            </div>
          </div>
          <ProgressBar value={derived?.progress_percent ?? 0} label={`${data.name} progress`} className="mt-5" />
          <p className="mt-3 text-[11px] leading-5 text-faint">
            {data.topic_count
              ? 'This value is the equal-weight mean of Topic progress. It is not stored separately.'
              : 'Add a Topic to start deriving progress for this path.'}
          </p>
        </section>

        <section className="rounded-2xl border border-line bg-surface/50 p-5">
          <SectionHeading title="What this path needs" />
          <dl className="space-y-3">
            <div className="flex items-start justify-between gap-4 border-b border-line/70 pb-3">
              <dt className="text-[12px] text-muted">Open tasks</dt>
              <dd className="text-[12px] font-medium text-paper tabular-nums">
                {data.topics.reduce((sum, topic) => sum + topic.open_task_count, 0)}
              </dd>
            </div>
            <div className="flex items-start justify-between gap-4 border-b border-line/70 pb-3">
              <dt className="text-[12px] text-muted">Resources</dt>
              <dd className="text-[12px] font-medium text-paper tabular-nums">
                {data.topics.reduce((sum, topic) => sum + topic.resource_count, 0)}
              </dd>
            </div>
            <div className="flex items-start justify-between gap-4">
              <dt className="text-[12px] text-muted">Sessions</dt>
              <dd className="text-[12px] font-medium text-paper tabular-nums">
                {data.topics.reduce((sum, topic) => sum + topic.session_count, 0)}
              </dd>
            </div>
          </dl>
          <p className="mt-4 border-t border-line pt-3 text-[11px] leading-5 text-faint">
            Deleting this path never deletes its Topics. It only removes the grouping.
          </p>
        </section>
      </div>

      <section className="mt-5 rounded-2xl border border-line bg-surface/50">
        <div className="border-b border-line px-5 py-4">
          <SectionHeading
            title={`Topics · ${data.topics.length}`}
            aside={
              <Button size="sm" variant="ghost" onClick={() => setAddTopicsOpen(true)}>
                <Plus className="size-3.5" aria-hidden="true" /> Add
              </Button>
            }
          />
          {data.topics.length ? (
            <p className="text-[12px] leading-5 text-faint">
              Each Topic has its own progress. Remove a Topic from this path without deleting the Topic.
            </p>
          ) : null}
        </div>

        {data.topics.length ? (
          <ul className="divide-y divide-line">
            {data.topics.map((topic) => {
              const itemProgress = derived?.topics.find((item) => item.topic_id === topic.topic_id)
              return (
                <li key={topic.topic_id} className="flex flex-col gap-3 px-5 py-4 sm:flex-row sm:items-center">
                  <div className="min-w-0 flex-1">
                    <Link
                      to={`/topics/${topic.topic_id}`}
                      className="text-[13px] font-medium text-paper transition-colors hover:text-brass-strong focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-brass/50"
                    >
                      {topic.name}
                    </Link>
                    <div className="mt-2 flex items-center gap-3">
                      <ProgressBar
                        value={itemProgress?.percent ?? topic.progress_percent}
                        label={`${topic.name} progress`}
                        className="max-w-sm"
                      />
                      <span className="shrink-0 text-[10px] tabular-nums text-faint">
                        {itemProgress?.percent ?? topic.progress_percent}%
                      </span>
                    </div>
                  </div>
                  <div className="flex shrink-0 items-center gap-3 text-[10px] text-faint">
                    <span>{itemProgress?.completed_sessions ?? topic.session_count} sessions</span>
                    <span>{itemProgress?.completed_tasks ?? 0}/{itemProgress?.total_tasks ?? topic.task_count} tasks</span>
                    <button
                      type="button"
                      aria-label={`Remove ${topic.name} from this path`}
                      title="Remove from path"
                      onClick={() => removeTopic.mutate(topic.topic_id)}
                      disabled={removeTopic.isPending && removeTopic.variables === topic.topic_id}
                      className="flex size-7 items-center justify-center rounded-md text-faint transition-colors hover:bg-rose/10 hover:text-rose focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-brass/50 disabled:opacity-45"
                    >
                      <X className="size-3.5" aria-hidden="true" />
                    </button>
                  </div>
                </li>
              )
            })}
          </ul>
        ) : (
          <div className="p-5">
            <EmptyState
              icon={<Route className="size-5" />}
              title="No Topics in this path"
              description="Add at least one Topic to derive a progress value."
              action={
                <Button variant="primary" onClick={() => setAddTopicsOpen(true)}>
                  <Plus className="size-4" aria-hidden="true" /> Add Topics
                </Button>
              }
            />
          </div>
        )}
      </section>

      {editOpen ? (
        <PathFormModal
          path={data}
          topics={topics.data?.data ?? []}
          onClose={() => setEditOpen(false)}
          onSaved={() => {
            setEditOpen(false)
            queryClient.invalidateQueries({ queryKey: ['paths'] })
          }}
        />
      ) : null}
      {addTopicsOpen ? (
        <AddTopicsModal pathId={data.learning_path_id} existing={existingIds} onClose={() => setAddTopicsOpen(false)} />
      ) : null}
      <ConfirmDialog
        open={deleteOpen}
        onOpenChange={setDeleteOpen}
        title={`Delete ${data.name}?`}
        description="The path is removed. Every Topic in it stays in your library with its history."
        confirmLabel="Delete path"
        loading={remove.isPending}
        onConfirm={() => remove.mutate()}
      />
    </div>
  )
}
