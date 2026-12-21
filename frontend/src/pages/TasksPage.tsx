// Learning Tasks: one concrete next action per Topic.

import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import {
  Archive,
  Check,
  Clock,
  ListChecks,
  Plus,
  Search,
  TriangleAlert,
} from 'lucide-react'
import { useState } from 'react'
import { Link } from 'react-router-dom'
import { toast } from 'sonner'

import { PageHeader } from '../components/AppShell'
import {
  Badge,
  Button,
  ConfirmDialog,
  EmptyState,
  Field,
  IconButton,
  Input,
  Modal,
  Segmented,
  Select,
  Skeleton,
  Textarea,
} from '../components/ui'
import { api } from '../lib/api'
import type { LearningTask, Topic } from '../lib/types'
import {
  cn,
  dueLabel,
  errorMessage,
  formatDate,
  pluralize,
  relativeTime,
  toDateTimeInput,
  todayInputValue,
} from '../lib/utils'

type TaskView = 'open' | 'completed' | 'overdue' | 'all'

const PRIORITY_TONES: Record<string, 'rose' | 'neutral' | 'quiet'> = {
  high: 'rose',
  medium: 'neutral',
  low: 'quiet',
}

function TaskFormModal({
  task,
  topics,
  onClose,
}: {
  task?: LearningTask
  topics: Topic[]
  onClose: () => void
}) {
  const queryClient = useQueryClient()
  const editing = Boolean(task)
  const [topicId, setTopicId] = useState(task?.topic_id ?? '')
  const [title, setTitle] = useState(task?.title ?? '')
  const [description, setDescription] = useState(task?.description ?? '')
  const [priority, setPriority] = useState<string>(task?.priority ?? 'medium')
  const [status, setStatus] = useState<string>(task?.status ?? 'pending')
  const [dueAt, setDueAt] = useState(task?.due_at ? toDateTimeInput(task.due_at) : '')
  const [error, setError] = useState('')

  const save = useMutation({
    mutationFn: () => {
      const due = dueAt ? new Date(dueAt).toISOString() : null
      if (editing) {
        return api.tasks.update(task!.task_id, {
          title,
          description: description.trim() || null,
          priority,
          status,
          due_at: due,
        })
      }
      return api.tasks.create({
        topic_id: topicId,
        title,
        description: description.trim() || null,
        priority,
        due_at: due,
      })
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['tasks'] })
      queryClient.invalidateQueries({ queryKey: ['topics'] })
      queryClient.invalidateQueries({ queryKey: ['dashboard'] })
      toast.success(editing ? 'Task updated.' : 'Task created.')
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
      title={editing ? 'Edit Learning Task' : 'Create a Learning Task'}
      description={
        editing
          ? 'Change the action, its priority or its due date.'
          : 'A Task is one concrete next action inside a Topic. Keep it small enough to finish.'
      }
      size="sm"
      footer={
        <>
          <Button onClick={onClose} disabled={save.isPending}>
            Cancel
          </Button>
          <Button
            variant="primary"
            loading={save.isPending}
            onClick={() => {
              if (!editing && !topicId) {
                setError('Choose a Topic for this Task.')
                return
              }
              if (!title.trim()) {
                setError('Enter a Task title.')
                return
              }
              setError('')
              save.mutate()
            }}
          >
            {editing ? 'Save changes' : 'Add task'}
          </Button>
        </>
      }
    >
      <div className="space-y-4">
        {!editing ? (
          <Field label="Topic" htmlFor="task-topic">
            <Select id="task-topic" value={topicId} onChange={(event) => setTopicId(event.target.value)}>
              <option value="">Choose a Topic</option>
              {topics.map((topic) => (
                <option key={topic.topic_id} value={topic.topic_id}>
                  {topic.name}
                </option>
              ))}
            </Select>
          </Field>
        ) : (
          <p className="text-[11px] text-faint">
            Topic: <span className="text-paper">{task?.topic_name}</span>
          </p>
        )}
        <Field label="Task" htmlFor="task-title">
          <Input
            id="task-title"
            value={title}
            onChange={(event) => setTitle(event.target.value)}
            placeholder="Work through exercises 1 to 4"
            autoFocus
            maxLength={240}
          />
        </Field>
        <Field label="Description" htmlFor="task-description" hint="Optional. Add the finish line or the constraint.">
          <Textarea
            id="task-description"
            value={description}
            onChange={(event) => setDescription(event.target.value)}
            rows={2}
            placeholder="Check each answer against the worked example."
          />
        </Field>
        <div className="grid grid-cols-2 gap-3">
          <Field label="Priority" htmlFor="task-priority">
            <Select id="task-priority" value={priority} onChange={(event) => setPriority(event.target.value)}>
              <option value="low">Low</option>
              <option value="medium">Medium</option>
              <option value="high">High</option>
            </Select>
          </Field>
          {editing ? (
            <Field label="Status" htmlFor="task-status">
              <Select id="task-status" value={status} onChange={(event) => setStatus(event.target.value)}>
                <option value="pending">Pending</option>
                <option value="in_progress">In progress</option>
                <option value="completed">Completed</option>
              </Select>
            </Field>
          ) : (
            <Field label="Due" htmlFor="task-due" hint="Optional">
              <Input
                id="task-due"
                type="datetime-local"
                min={`${todayInputValue()}T00:00`}
                value={dueAt}
                onChange={(event) => setDueAt(event.target.value)}
              />
            </Field>
          )}
        </div>
        {editing ? (
          <Field label="Due" htmlFor="task-due-edit" hint="Optional. Clear it to remove the deadline.">
            <Input
              id="task-due-edit"
              type="datetime-local"
              value={dueAt}
              onChange={(event) => setDueAt(event.target.value)}
            />
          </Field>
        ) : null}
        {error ? (
          <p className="rounded-lg border border-rose/30 bg-rose/10 px-3 py-2 text-[12px] leading-5 text-rose" role="alert">
            {error}
          </p>
        ) : null}
      </div>
    </Modal>
  )
}

function TaskItem({
  task,
  onEdit,
  onComplete,
  onArchive,
  completing,
  archiving,
}: {
  task: LearningTask
  onEdit: () => void
  onComplete: () => void
  onArchive: () => void
  completing: boolean
  archiving: boolean
}) {
  const completed = task.status === 'completed'
  const overdue = Boolean(task.due_at && !completed && new Date(task.due_at) < new Date())
  return (
    <li className="flex flex-col gap-3 px-4 py-3.5 transition-colors hover:bg-raised/40 sm:flex-row sm:items-start">
      <button
        type="button"
        aria-label={completed ? `${task.title} is completed` : `Complete ${task.title}`}
        onClick={onComplete}
        disabled={completed || completing}
        className={cn(
          'mt-0.5 flex size-4.5 shrink-0 items-center justify-center rounded-[5px] border transition-colors',
          completed
            ? 'border-mint/45 bg-mint/15 text-mint'
            : 'border-line-strong text-transparent hover:border-mint/55 hover:bg-mint/10 hover:text-mint',
          'focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-brass/50 disabled:opacity-55',
        )}
      >
        <Check className="size-3" strokeWidth={3} aria-hidden="true" />
      </button>

      <div className="min-w-0 flex-1">
        <div className="flex flex-wrap items-center gap-2">
          <p className={cn('text-[13px] font-medium', completed ? 'text-muted line-through' : 'text-paper')}>
            {task.title}
          </p>
          <Badge tone={PRIORITY_TONES[task.priority] ?? 'neutral'}>{task.priority}</Badge>
          {task.status === 'in_progress' ? <Badge tone="sky">In progress</Badge> : null}
          {completed ? <Badge tone="mint">Done {relativeTime(task.completed_at)}</Badge> : null}
        </div>
        <p className="mt-0.5 flex flex-wrap items-center gap-x-2 text-[11px] text-faint">
          <Link
            to={`/topics/${task.topic_id}`}
            className="transition-colors hover:text-paper focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-brass/50"
          >
            {task.topic_name}
          </Link>
          <span aria-hidden="true">·</span>
          <span className={overdue ? 'inline-flex items-center gap-1 text-rose' : 'inline-flex items-center gap-1'}>
            {overdue ? <TriangleAlert className="size-3" aria-hidden="true" /> : <Clock className="size-3" aria-hidden="true" />}
            {dueLabel(task.due_at)}
          </span>
        </p>
        {task.description ? (
          <p className="mt-1 line-clamp-1 text-[11px] leading-5 text-faint">{task.description}</p>
        ) : null}
      </div>

      <div className="flex shrink-0 items-center gap-1">
        <span className="mr-1 hidden text-[10px] text-faint sm:block">{formatDate(task.created_at)}</span>
        <Button size="sm" variant="ghost" onClick={onEdit}>
          Edit
        </Button>
        <IconButton
          label={`Archive ${task.title}`}
          onClick={onArchive}
          disabled={archiving}
        >
          <Archive className="size-3.5" aria-hidden="true" />
        </IconButton>
      </div>
    </li>
  )
}

export function TasksPage() {
  const queryClient = useQueryClient()
  const [view, setView] = useState<TaskView>('open')
  const [priority, setPriority] = useState('')
  const [topicId, setTopicId] = useState('')
  const [search, setSearch] = useState('')
  const [modal, setModal] = useState<{ task?: LearningTask } | null>(null)
  const [archiveTarget, setArchiveTarget] = useState<LearningTask | null>(null)

  const topics = useQuery({
    queryKey: ['topics', 'list', 'all'],
    queryFn: () => api.topics.list({ page_size: 100 }),
  })

  const tasks = useQuery({
    queryKey: ['tasks', 'list', view, priority, topicId, search],
    queryFn: () =>
      api.tasks.list({
        page_size: 100,
        status: view === 'open' ? undefined : view === 'completed' ? 'completed' : undefined,
        overdue: view === 'overdue',
        priority: priority || undefined,
        topic_id: topicId || undefined,
        q: search || undefined,
      }),
  })

  const complete = useMutation({
    mutationFn: (task: LearningTask) => api.tasks.complete(task.task_id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['tasks'] })
      queryClient.invalidateQueries({ queryKey: ['topics'] })
      queryClient.invalidateQueries({ queryKey: ['dashboard'] })
      queryClient.invalidateQueries({ queryKey: ['gamification'] })
      toast.success('Task completed. XP awarded once.')
    },
    onError: (cause) => toast.error(errorMessage(cause)),
  })

  const archive = useMutation({
    mutationFn: (task: LearningTask) => api.tasks.remove(task.task_id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['tasks'] })
      queryClient.invalidateQueries({ queryKey: ['topics'] })
      queryClient.invalidateQueries({ queryKey: ['dashboard'] })
      toast.success('Task archived. Its completed history stays with the Topic.')
      setArchiveTarget(null)
    },
    onError: (cause) => toast.error(errorMessage(cause)),
  })

  const items = tasks.data?.data ?? []
  const pending = items.filter((task) => task.status !== 'completed').length

  return (
    <div>
      <PageHeader
        title="Tasks"
        description="Small, concrete actions attached to a Topic. Completion is the clearest signal of real learning."
        actions={
          <Button variant="primary" onClick={() => setModal({})}>
            <Plus className="size-4" aria-hidden="true" /> New task
          </Button>
        }
      />

      <div className="mb-4 flex flex-col gap-3 rounded-2xl border border-line bg-surface/40 p-3 xl:flex-row xl:items-center">
        <Segmented
          value={view}
          onChange={setView}
          label="Filter Tasks"
          options={[
            { value: 'open', label: 'Open' },
            { value: 'overdue', label: 'Overdue' },
            { value: 'completed', label: 'Completed' },
            { value: 'all', label: 'All' },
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
            placeholder="Search tasks"
            aria-label="Search Tasks"
            className="h-9 pl-8 text-[12px]"
          />
        </div>
        <Select
          value={priority}
          onChange={(event) => setPriority(event.target.value)}
          aria-label="Filter by priority"
          className="h-9 text-[12px] xl:w-36"
        >
          <option value="">All priorities</option>
          <option value="high">High</option>
          <option value="medium">Medium</option>
          <option value="low">Low</option>
        </Select>
        <Select
          value={topicId}
          onChange={(event) => setTopicId(event.target.value)}
          aria-label="Filter by Topic"
          className="h-9 text-[12px] xl:w-48"
        >
          <option value="">All Topics</option>
          {(topics.data?.data ?? []).map((topic) => (
            <option key={topic.topic_id} value={topic.topic_id}>
              {topic.name}
            </option>
          ))}
        </Select>
      </div>

      {tasks.isLoading ? (
        <div className="space-y-2">
          {Array.from({ length: 6 }).map((_, index) => (
            <Skeleton key={index} className="h-16" />
          ))}
        </div>
      ) : tasks.error ? (
        <div className="rounded-xl border border-rose/25 bg-rose/5 p-5 text-[13px] text-rose">
          {errorMessage(tasks.error)}
        </div>
      ) : items.length ? (
        <div className="overflow-hidden rounded-2xl border border-line bg-surface/45">
          <ul className="divide-y divide-line">
            {items.map((task) => (
              <TaskItem
                key={task.task_id}
                task={task}
                completing={complete.isPending && complete.variables?.task_id === task.task_id}
                archiving={archive.isPending && archive.variables?.task_id === task.task_id}
                onEdit={() => setModal({ task })}
                onComplete={() => complete.mutate(task)}
                onArchive={() => setArchiveTarget(task)}
              />
            ))}
          </ul>
        </div>
      ) : (
        <EmptyState
          icon={<ListChecks className="size-5" />}
          title={
            search || priority || topicId
              ? 'No Tasks match these filters'
              : view === 'completed'
                ? 'No completed Tasks yet'
                : view === 'overdue'
                  ? 'No overdue Tasks'
                  : 'No open Tasks'
          }
          description="A Task should be small enough to finish in one sitting. Add one to a Topic to keep the next action visible."
          action={
            <Button variant="primary" onClick={() => setModal({})}>
              <Plus className="size-4" aria-hidden="true" /> Add a Task
            </Button>
          }
        />
      )}

      <p className="mt-4 text-[11px] text-faint">
        {items.length} {pluralize(items.length, 'task')} · {pending} open in this view · archived Tasks are read-only history.
      </p>

      {modal ? (
        <TaskFormModal
          task={modal.task}
          topics={topics.data?.data ?? []}
          onClose={() => setModal(null)}
        />
      ) : null}
      <ConfirmDialog
        open={Boolean(archiveTarget)}
        onOpenChange={(open) => {
          if (!open) setArchiveTarget(null)
        }}
        title={`Archive ${archiveTarget?.title ?? 'this Task'}?`}
        description="The Task leaves the active list. Its recorded history stays with the Topic."
        confirmLabel="Archive task"
        loading={archive.isPending}
        onConfirm={() => archiveTarget && archive.mutate(archiveTarget)}
      />
    </div>
  )
}
