// One Project and the Topics that support it.

import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { ArrowLeft, FolderKanban, Pencil, Plus, Trash2, X } from 'lucide-react'
import { useState } from 'react'
import { Link, useNavigate, useParams } from 'react-router-dom'
import { toast } from 'sonner'

import { PageHeader, SectionHeading } from '../components/AppShell'
import { ProjectFormModal } from '../components/ProjectFormModal'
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
import type { Project } from '../lib/types'
import { errorMessage, pluralize, relativeTime } from '../lib/utils'

const STATUS_TONES: Record<string, 'sky' | 'mint' | 'brass' | 'neutral'> = {
  planning: 'sky',
  active: 'mint',
  completed: 'brass',
  archived: 'neutral',
}

function ManageTopicsModal({
  project,
  onClose,
}: {
  project: Project
  onClose: () => void
}) {
  const queryClient = useQueryClient()
  const [selected, setSelected] = useState<string[]>(
    project.topics.map((topic) => topic.topic_id),
  )
  const [error, setError] = useState('')
  const topics = useQuery({
    queryKey: ['topics', 'list', 'all'],
    queryFn: () => api.topics.list({ page_size: 100 }),
  })

  const save = useMutation({
    mutationFn: () => api.projects.replaceTopics(project.project_id, selected),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['projects'] })
      queryClient.invalidateQueries({ queryKey: ['topics'] })
      queryClient.invalidateQueries({ queryKey: ['dashboard'] })
      toast.success('Project Topics updated.')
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
      title="Manage Project Topics"
      description="Select the Topics this Project uses. This changes the grouping only."
      size="sm"
      footer={
        <>
          <Button onClick={onClose} disabled={save.isPending}>
            Cancel
          </Button>
          <Button variant="primary" loading={save.isPending} onClick={() => save.mutate()}>
            Save Topics
          </Button>
        </>
      }
    >
      {topics.isLoading ? (
        <Skeleton className="h-40" />
      ) : (
        <TopicMultiSelect
          topics={topics.data?.data ?? []}
          value={selected}
          onChange={setSelected}
          label="Topics"
          hint="You can link no Topics while the Project is still taking shape."
        />
      )}
      {error ? <p className="mt-3 text-[12px] leading-5 text-rose">{error}</p> : null}
    </Modal>
  )
}

export function ProjectDetailPage() {
  const { projectId } = useParams()
  const navigate = useNavigate()
  const queryClient = useQueryClient()
  const [editOpen, setEditOpen] = useState(false)
  const [topicsOpen, setTopicsOpen] = useState(false)
  const [deleteOpen, setDeleteOpen] = useState(false)

  const project = useQuery({
    queryKey: ['projects', projectId],
    queryFn: () => api.projects.get(projectId!),
    enabled: Boolean(projectId),
  })
  const topics = useQuery({
    queryKey: ['topics', 'list', 'all'],
    queryFn: () => api.topics.list({ page_size: 100 }),
  })

  const removeTopic = useMutation({
    mutationFn: (topicId: string) => api.projects.removeTopic(projectId!, topicId),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['projects'] })
      queryClient.invalidateQueries({ queryKey: ['topics'] })
      toast.success('Topic unlinked. The Topic remains in your library.')
    },
    onError: (cause) => toast.error(errorMessage(cause)),
  })

  const remove = useMutation({
    mutationFn: () => api.projects.remove(projectId!),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['projects'] })
      queryClient.invalidateQueries({ queryKey: ['dashboard'] })
      toast.success('Project deleted. Its Topics remain.')
      navigate('/projects')
    },
    onError: (cause) => toast.error(errorMessage(cause)),
  })

  if (project.isLoading) {
    return (
      <div className="space-y-4">
        <Skeleton className="h-10 w-64" />
        <Skeleton className="h-44" />
        <Skeleton className="h-64" />
      </div>
    )
  }

  if (project.error || !project.data) {
    return (
      <div className="rounded-2xl border border-rose/25 bg-rose/5 p-6">
        <h1 className="text-[18px] font-semibold text-paper">This Project did not load.</h1>
        <p className="mt-1 text-[13px] leading-6 text-muted">{errorMessage(project.error)}</p>
        <Link to="/projects" className="mt-4 inline-block">
          <Button>Back to Projects</Button>
        </Link>
      </div>
    )
  }

  const data = project.data

  return (
    <div>
      <Link
        to="/projects"
        className="mb-4 inline-flex items-center gap-1.5 text-[12px] text-faint transition-colors hover:text-paper focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-brass/50"
      >
        <ArrowLeft className="size-3.5" aria-hidden="true" /> All Projects
      </Link>

      <PageHeader
        title={data.name}
        description={data.description ?? 'No description yet. Edit the Project to state the result it produces.'}
        actions={
          <>
            <Button size="sm" onClick={() => setTopicsOpen(true)}>
              <Plus className="size-3.5" aria-hidden="true" /> Manage Topics
            </Button>
            <Button size="sm" onClick={() => setEditOpen(true)}>
              <Pencil className="size-3.5" aria-hidden="true" /> Edit
            </Button>
            <Button size="sm" variant="danger" onClick={() => setDeleteOpen(true)}>
              <Trash2 className="size-3.5" aria-hidden="true" /> Delete
            </Button>
          </>
        }
      />

      <div className="grid gap-4 lg:grid-cols-[1.3fr_1fr]">
        <section className="rounded-2xl border border-line bg-surface/50 p-5">
          <Badge tone={STATUS_TONES[data.status] ?? 'neutral'}>{data.status}</Badge>
          <p className="mt-4 text-[13px] leading-6 text-muted">
            {data.description ??
              'A Project connects several Topics under one outcome. Use it for work that leaves the library, such as an app, a report or a study guide.'}
          </p>
          <dl className="mt-5 grid grid-cols-2 gap-4 border-t border-line pt-4">
            <div>
              <dt className="text-[10px] uppercase tracking-[0.12em] text-faint">Topics</dt>
              <dd className="mt-1 text-[15px] font-semibold text-paper tabular-nums">
                {data.topics.length}
              </dd>
            </div>
            <div>
              <dt className="text-[10px] uppercase tracking-[0.12em] text-faint">Updated</dt>
              <dd className="mt-1 text-[13px] font-medium text-paper">{relativeTime(data.updated_at)}</dd>
            </div>
          </dl>
        </section>

        <section className="rounded-2xl border border-line bg-surface/50 p-5">
          <SectionHeading title="How a Project differs" />
          <ul className="space-y-3 text-[12px] leading-5 text-muted">
            <li className="flex gap-2">
              <span className="mt-1.5 size-1.5 shrink-0 rounded-full bg-brass" aria-hidden="true" />
              Topic progress comes from completed Tasks and Sessions, never from a Project.
            </li>
            <li className="flex gap-2">
              <span className="mt-1.5 size-1.5 shrink-0 rounded-full bg-brass" aria-hidden="true" />
              Deleting a Project keeps every Topic, Resource and learning record.
            </li>
            <li className="flex gap-2">
              <span className="mt-1.5 size-1.5 shrink-0 rounded-full bg-brass" aria-hidden="true" />
              A Project can use the same Topic as a Learning Path without a conflict.
            </li>
          </ul>
        </section>
      </div>

      <section className="mt-5 overflow-hidden rounded-2xl border border-line bg-surface/50">
        <div className="flex items-center justify-between gap-3 border-b border-line px-5 py-4">
          <SectionHeading title={`Topics · ${data.topics.length}`} className="mb-0" />
          <Button size="sm" variant="ghost" onClick={() => setTopicsOpen(true)}>
            <Plus className="size-3.5" aria-hidden="true" /> Manage
          </Button>
        </div>

        {data.topics.length ? (
          <ul className="divide-y divide-line">
            {data.topics.map((topicRef) => {
              const topic = (topics.data?.data ?? []).find(
                (item) => item.topic_id === topicRef.topic_id,
              )
              return (
                <li key={topicRef.topic_id} className="flex flex-col gap-3 px-5 py-4 sm:flex-row sm:items-center">
                  <div className="min-w-0 flex-1">
                    <Link
                      to={`/topics/${topicRef.topic_id}`}
                      className="text-[13px] font-medium text-paper transition-colors hover:text-brass-strong focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-brass/50"
                    >
                      {topicRef.name}
                    </Link>
                    <div className="mt-2 flex items-center gap-3">
                      <ProgressBar
                        value={topic?.progress_percent ?? 0}
                        label={`${topicRef.name} progress`}
                        className="max-w-sm"
                      />
                      <span className="shrink-0 text-[10px] tabular-nums text-faint">
                        {topic?.progress_percent ?? 0}%
                      </span>
                    </div>
                  </div>
                  <div className="flex shrink-0 items-center gap-3 text-[10px] text-faint">
                    <span>{topic?.open_task_count ?? 0} open {pluralize(topic?.open_task_count ?? 0, 'task')}</span>
                    <button
                      type="button"
                      aria-label={`Unlink ${topicRef.name}`}
                      title="Unlink Topic"
                      onClick={() => removeTopic.mutate(topicRef.topic_id)}
                      disabled={removeTopic.isPending && removeTopic.variables === topicRef.topic_id}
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
              icon={<FolderKanban className="size-5" />}
              title="No Topics linked"
              description="Link the Topics that supply this Project with knowledge and material."
              action={
                <Button variant="primary" onClick={() => setTopicsOpen(true)}>
                  <Plus className="size-4" aria-hidden="true" /> Manage Topics
                </Button>
              }
            />
          </div>
        )}
      </section>

      {editOpen ? (
        <ProjectFormModal
          project={data}
          topics={topics.data?.data ?? []}
          onClose={() => setEditOpen(false)}
          onSaved={() => {
            setEditOpen(false)
            queryClient.invalidateQueries({ queryKey: ['projects'] })
          }}
        />
      ) : null}
      {topicsOpen ? <ManageTopicsModal project={data} onClose={() => setTopicsOpen(false)} /> : null}
      <ConfirmDialog
        open={deleteOpen}
        onOpenChange={setDeleteOpen}
        title={`Delete ${data.name}?`}
        description="The Project is removed. Every linked Topic and its learning history remain."
        confirmLabel="Delete project"
        loading={remove.isPending}
        onConfirm={() => remove.mutate()}
      />
    </div>
  )
}
