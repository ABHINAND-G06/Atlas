// Topic organization: a nested library with one focused detail surface.

import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import {
  Archive,
  ArrowRight,
  BookOpen,
  Check,
  ChevronRight,
  ListChecks,
  Plus,
  RotateCcw,
  Search,
  Timer,
  Waypoints,
} from 'lucide-react'
import { useEffect, useMemo, useState, type ReactNode } from 'react'
import { useNavigate, useParams } from 'react-router-dom'
import { toast } from 'sonner'

import { PageHeader, SectionHeading } from '../components/AppShell'
import {
  Badge,
  Button,
  ButtonLink,
  ConfirmDialog,
  EmptyState,
  Field,
  Input,
  Modal,
  ProgressBar,
  Segmented,
  Select,
  Skeleton,
  Textarea,
} from '../components/ui'
import { api } from '../lib/api'
import type { LearningTask, Topic, TopicNode } from '../lib/types'
import {
  RESOURCE_TYPE_LABELS,
  cn,
  errorMessage,
  formatDate,
  formatMinutes,
  pluralize,
  relativeTime,
  todayInputValue,
} from '../lib/utils'

function filterTree(nodes: TopicNode[], term: string): TopicNode[] {
  const clean = term.trim().toLowerCase()
  if (!clean) return nodes
  return nodes.flatMap((node) => {
    const children = filterTree(node.children, clean)
    if (node.name.toLowerCase().includes(clean) || children.length) {
      return [{ ...node, children }]
    }
    return []
  })
}

function findNode(nodes: TopicNode[], id: string): TopicNode | null {
  for (const node of nodes) {
    if (node.topic_id === id) return node
    const child = findNode(node.children, id)
    if (child) return child
  }
  return null
}

function flattenTree(nodes: TopicNode[], depth = 0): Array<TopicNode & { depth: number }> {
  return nodes.flatMap((node) => [{ ...node, depth }, ...flattenTree(node.children, depth + 1)])
}

function descendantIds(node: TopicNode | null): Set<string> {
  const ids = new Set<string>()
  if (!node) return ids
  for (const child of node.children) {
    ids.add(child.topic_id)
    for (const nested of descendantIds(child)) ids.add(nested)
  }
  return ids
}

function TreeRow({
  node,
  depth,
  selected,
  expanded,
  onSelect,
  onToggle,
}: {
  node: TopicNode
  depth: number
  selected: boolean
  expanded: boolean
  onSelect: () => void
  onToggle: () => void
}) {
  const hasChildren = node.children.length > 0
  return (
    <li>
      <div
        className={cn(
          'group flex items-center gap-1 rounded-lg pr-1 transition-colors',
          selected ? 'bg-brass/10' : 'hover:bg-raised',
        )}
        style={{ paddingLeft: `${depth * 13}px` }}
      >
        <button
          type="button"
          onClick={onToggle}
          aria-label={hasChildren ? `${expanded ? 'Collapse' : 'Expand'} ${node.name}` : undefined}
          aria-expanded={hasChildren ? expanded : undefined}
          disabled={!hasChildren}
          className={cn(
            'flex size-6 shrink-0 items-center justify-center rounded-md text-faint transition-colors',
            hasChildren ? 'hover:text-paper' : 'opacity-0',
          )}
        >
          <ChevronRight
            className={cn('size-3.5 transition-transform duration-150', expanded ? 'rotate-90' : '')}
            aria-hidden="true"
          />
        </button>
        <button
          type="button"
          onClick={onSelect}
          className="flex min-w-0 flex-1 items-center gap-2 py-1.5 text-left focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-brass/40"
        >
          <span
            className={cn(
              'size-1.5 shrink-0 rounded-full',
              selected ? 'bg-brass' : node.status === 'archived' ? 'bg-faint/50' : 'bg-line-strong',
            )}
            aria-hidden="true"
          />
          <span
            className={cn(
              'truncate text-[12.5px] leading-5',
              selected ? 'font-medium text-brass-strong' : 'text-muted group-hover:text-paper',
            )}
          >
            {node.name}
          </span>
          {node.open_task_count > 0 ? (
            <span className="ml-auto shrink-0 rounded px-1 text-[10px] tabular-nums text-faint">
              {node.open_task_count}
            </span>
          ) : null}
        </button>
      </div>
    </li>
  )
}

function TopicTree({
  nodes,
  selectedId,
  search,
  onSearch,
  onSelect,
  status,
  onStatus,
}: {
  nodes: TopicNode[]
  selectedId?: string
  search: string
  onSearch: (value: string) => void
  onSelect: (id: string) => void
  status: 'active' | 'archived'
  onStatus: (value: 'active' | 'archived') => void
}) {
  const [collapsed, setCollapsed] = useState<Set<string>>(new Set())

  const filtered = useMemo(() => filterTree(nodes, search), [nodes, search])

  function render(nodesToRender: TopicNode[], depth = 0): ReactNode {
    return nodesToRender.map((node) => {
      const expanded = search.trim().length > 0 || !collapsed.has(node.topic_id)
      return (
        <div key={node.topic_id}>
          <TreeRow
            node={node}
            depth={depth}
            selected={selectedId === node.topic_id}
            expanded={expanded}
            onSelect={() => {
              onSelect(node.topic_id)
            }}
            onToggle={() => {
              setCollapsed((current) => {
                const next = new Set(current)
                if (next.has(node.topic_id)) next.delete(node.topic_id)
                else next.add(node.topic_id)
                return next
              })
            }}
          />
          {node.children.length && expanded ? (
            <ul className="space-y-0.5">{render(node.children, depth + 1)}</ul>
          ) : null}
        </div>
      )
    })
  }

  return (
    <aside className="rounded-2xl border border-line bg-surface/50 p-3 lg:sticky lg:top-6 lg:max-h-[calc(100dvh-3rem)] lg:overflow-y-auto">
      <div className="flex items-center justify-between gap-2 px-1">
        <h2 className="text-[13px] font-semibold text-paper">Topic library</h2>
        <Badge tone="quiet">{nodes.length}</Badge>
      </div>
      <div className="mt-3 space-y-2">
        <div className="relative">
          <Search
            className="pointer-events-none absolute left-3 top-1/2 size-3.5 -translate-y-1/2 text-faint"
            aria-hidden="true"
          />
          <Input
            value={search}
            onChange={(event) => onSearch(event.target.value)}
            placeholder="Find a Topic"
            aria-label="Find a Topic"
            className="h-9 pl-8 text-[12px]"
          />
        </div>
        <Segmented
          value={status}
          onChange={onStatus}
          label="Topic status"
          options={[
            { value: 'active', label: 'Active' },
            { value: 'archived', label: 'Archived' },
          ]}
        />
      </div>
      {filtered.length ? (
        <ul className="mt-3 space-y-0.5">{render(filtered)}</ul>
      ) : (
        <div className="mt-3 rounded-lg border border-dashed border-line px-3 py-6 text-center">
          <p className="text-[12px] text-muted">
            {search ? 'No Topic matches this search.' : status === 'archived' ? 'No archived Topics.' : 'No Topics yet.'}
          </p>
        </div>
      )}
    </aside>
  )
}

interface TopicModalState {
  mode: 'create' | 'edit'
  parentId?: string | null
  topic?: Topic
}

function TopicFormModal({
  state,
  nodes,
  onClose,
  onSaved,
}: {
  state: TopicModalState
  nodes: TopicNode[]
  onClose: () => void
  onSaved: (topic: Topic) => void
}) {
  const queryClient = useQueryClient()
  const [name, setName] = useState(state.topic?.name ?? '')
  const [description, setDescription] = useState(state.topic?.description ?? '')
  const [parentId, setParentId] = useState(state.topic?.parent_topic_id ?? state.parentId ?? '')
  const [error, setError] = useState('')

  const editingNode = state.topic ? findNode(nodes, state.topic.topic_id) : null
  const blocked = descendantIds(editingNode)
  if (state.topic) blocked.add(state.topic.topic_id)
  const options = flattenTree(nodes).filter((node) => !blocked.has(node.topic_id))

  const save = useMutation({
    mutationFn: () =>
      state.mode === 'create'
        ? api.topics.create({
            name,
            description: description.trim() || null,
            parent_topic_id: parentId || null,
          })
        : api.topics.update(state.topic!.topic_id, {
            name,
            description: description.trim() || null,
            parent_topic_id: parentId || null,
            move_to_root: parentId === '',
          }),
    onSuccess: (topic) => {
      queryClient.invalidateQueries({ queryKey: ['topics'] })
      queryClient.invalidateQueries({ queryKey: ['dashboard'] })
      toast.success(state.mode === 'create' ? 'Topic created.' : 'Topic updated.')
      onSaved(topic)
    },
    onError: (cause) => setError(errorMessage(cause)),
  })

  return (
    <Modal
      open
      onOpenChange={(open) => {
        if (!open) onClose()
      }}
      title={state.mode === 'create' ? 'Create a Topic' : 'Edit Topic'}
      description={
        state.mode === 'create'
          ? 'A Topic is one subject or branch. Nest it under a broader Topic when that helps.'
          : 'Change the name, description or place in the Topic tree.'
      }
      footer={
        <>
          <Button onClick={onClose} disabled={save.isPending}>
            Cancel
          </Button>
          <Button
            variant="primary"
            loading={save.isPending}
            onClick={() => {
              if (!name.trim()) {
                setError('Enter a Topic name.')
                return
              }
              setError('')
              save.mutate()
            }}
          >
            {state.mode === 'create' ? 'Create Topic' : 'Save changes'}
          </Button>
        </>
      }
    >
      <form
        className="space-y-4"
        onSubmit={(event) => {
          event.preventDefault()
          if (!name.trim()) {
            setError('Enter a Topic name.')
            return
          }
          setError('')
          save.mutate()
        }}
      >
        <Field label="Name" htmlFor="topic-name">
          <Input
            id="topic-name"
            value={name}
            onChange={(event) => setName(event.target.value)}
            placeholder="Linear algebra"
            autoFocus
            maxLength={160}
          />
        </Field>
        <Field label="Description" htmlFor="topic-description" hint="Optional. Keep it short and useful.">
          <Textarea
            id="topic-description"
            value={description}
            onChange={(event) => setDescription(event.target.value)}
            placeholder="The ideas, skills and questions in this Topic."
            rows={3}
          />
        </Field>
        <Field label="Parent Topic" htmlFor="topic-parent" hint="Leave empty to keep this Topic at the top level.">
          <Select id="topic-parent" value={parentId} onChange={(event) => setParentId(event.target.value)}>
            <option value="">No parent (top level)</option>
            {options.map((node) => (
              <option key={node.topic_id} value={node.topic_id}>
                {'— '.repeat(node.depth)}
                {node.name}
              </option>
            ))}
          </Select>
        </Field>
        {error ? (
          <p className="rounded-lg border border-rose/30 bg-rose/10 px-3 py-2 text-[12px] leading-5 text-rose" role="alert">
            {error}
          </p>
        ) : null}
      </form>
    </Modal>
  )
}

function TaskFormModal({
  topicId,
  onClose,
}: {
  topicId: string
  onClose: () => void
}) {
  const queryClient = useQueryClient()
  const [title, setTitle] = useState('')
  const [priority, setPriority] = useState('medium')
  const [dueAt, setDueAt] = useState('')
  const [error, setError] = useState('')

  const create = useMutation({
    mutationFn: () =>
      api.tasks.create({
        topic_id: topicId,
        title,
        priority,
        due_at: dueAt ? new Date(`${dueAt}T18:00:00`).toISOString() : null,
      }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['topics'] })
      queryClient.invalidateQueries({ queryKey: ['tasks'] })
      queryClient.invalidateQueries({ queryKey: ['dashboard'] })
      toast.success('Task added.')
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
      title="Add a Learning Task"
      description="A Task is one concrete next action for this Topic."
      size="sm"
      footer={
        <>
          <Button onClick={onClose} disabled={create.isPending}>
            Cancel
          </Button>
          <Button
            variant="primary"
            loading={create.isPending}
            onClick={() => {
              if (!title.trim()) {
                setError('Enter a task title.')
                return
              }
              setError('')
              create.mutate()
            }}
          >
            Add task
          </Button>
        </>
      }
    >
      <div className="space-y-4">
        <Field label="Task" htmlFor="topic-task-title">
          <Input
            id="topic-task-title"
            value={title}
            onChange={(event) => setTitle(event.target.value)}
            placeholder="Work through the first three exercises"
            autoFocus
            maxLength={240}
          />
        </Field>
        <div className="grid grid-cols-2 gap-3">
          <Field label="Priority" htmlFor="topic-task-priority">
            <Select id="topic-task-priority" value={priority} onChange={(event) => setPriority(event.target.value)}>
              <option value="low">Low</option>
              <option value="medium">Medium</option>
              <option value="high">High</option>
            </Select>
          </Field>
          <Field label="Due date" htmlFor="topic-task-due" hint="Optional">
            <Input
              id="topic-task-due"
              type="date"
              min={todayInputValue()}
              value={dueAt}
              onChange={(event) => setDueAt(event.target.value)}
            />
          </Field>
        </div>
        {error ? <p className="text-[12px] leading-5 text-rose">{error}</p> : null}
      </div>
    </Modal>
  )
}

function TopicDetail({ node, nodes }: { node: TopicNode; nodes: TopicNode[] }) {
  const queryClient = useQueryClient()
  const navigate = useNavigate()
  const [taskModal, setTaskModal] = useState(false)
  const [editState, setEditState] = useState<TopicModalState | null>(null)
  const [archiveOpen, setArchiveOpen] = useState(false)

  const resources = useQuery({
    queryKey: ['topics', node.topic_id, 'resources'],
    queryFn: () => api.topics.resources(node.topic_id, { page_size: 8, include_archived: true }),
  })
  const sessions = useQuery({
    queryKey: ['topics', node.topic_id, 'sessions'],
    queryFn: () => api.topics.sessions(node.topic_id, { page_size: 4 }),
  })
  const tasks = useQuery({
    queryKey: ['topics', node.topic_id, 'tasks'],
    queryFn: () => api.topics.tasks(node.topic_id),
  })

  const startSession = useMutation({
    mutationFn: () => api.sessions.start({ topic_id: node.topic_id }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['sessions'] })
      queryClient.invalidateQueries({ queryKey: ['dashboard'] })
      toast.success('Session started.')
      navigate('/sessions')
    },
    onError: (cause) => toast.error(errorMessage(cause)),
  })

  const completeTask = useMutation({
    mutationFn: (task: LearningTask) => api.tasks.complete(task.task_id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['topics'] })
      queryClient.invalidateQueries({ queryKey: ['tasks'] })
      queryClient.invalidateQueries({ queryKey: ['dashboard'] })
      toast.success('Task completed.')
    },
    onError: (cause) => toast.error(errorMessage(cause)),
  })

  const archive = useMutation({
    mutationFn: () =>
      api.topics.update(node.topic_id, {
        status: node.status === 'archived' ? 'active' : 'archived',
      }),
    onSuccess: (updated) => {
      queryClient.invalidateQueries({ queryKey: ['topics'] })
      setArchiveOpen(false)
      toast.success(updated.status === 'archived' ? 'Topic archived.' : 'Topic restored.')
      if (updated.status === 'archived') navigate('/topics')
    },
    onError: (cause) => toast.error(errorMessage(cause)),
  })

  const allOpenTasks = (tasks.data ?? []).filter((task) => task.status !== 'completed')

  return (
    <>
      <section className="overflow-hidden rounded-2xl border border-line bg-surface/50">
        <div className="border-b border-line px-5 py-5 sm:px-6">
          <div className="flex flex-col gap-4 sm:flex-row sm:items-start sm:justify-between">
            <div className="min-w-0">
              <div className="flex flex-wrap items-center gap-2">
                <Badge tone={node.status === 'active' ? 'mint' : 'neutral'}>
                  {node.status === 'active' ? 'Active Topic' : 'Archived Topic'}
                </Badge>
                {node.last_learned_at ? (
                  <span className="text-[11px] text-faint">Last studied {relativeTime(node.last_learned_at)}</span>
                ) : (
                  <span className="text-[11px] text-faint">Not studied yet</span>
                )}
              </div>
              <h2 className="mt-2 text-[26px] font-semibold leading-tight tracking-[-0.03em] text-paper">
                {node.name}
              </h2>
              <p className="mt-1.5 max-w-2xl text-[13px] leading-6 text-muted">
                {node.description ?? 'No description yet. Use this Topic to collect the material and next actions for this subject.'}
              </p>
            </div>
            <div className="flex shrink-0 flex-wrap gap-2">
              <Button size="sm" onClick={() => setEditState({ mode: 'edit', topic: node })}>
                Edit
              </Button>
              {node.status === 'archived' ? (
                <Button size="sm" onClick={() => archive.mutate()} loading={archive.isPending}>
                  <RotateCcw className="size-3.5" aria-hidden="true" /> Restore
                </Button>
              ) : (
                <Button size="sm" variant="danger" onClick={() => setArchiveOpen(true)}>
                  <Archive className="size-3.5" aria-hidden="true" /> Archive
                </Button>
              )}
              <Button
                size="sm"
                variant="primary"
                onClick={() => startSession.mutate()}
                loading={startSession.isPending}
              >
                <Timer className="size-3.5" aria-hidden="true" /> Start session
              </Button>
            </div>
          </div>

          <div className="mt-5 flex items-center gap-3">
            <ProgressBar value={node.progress_percent} label={`${node.name} progress`} className="max-w-sm" />
            <span className="text-[11px] font-medium tabular-nums text-muted">{node.progress_percent}%</span>
            <span className="text-[11px] text-faint">topic progress</span>
          </div>
        </div>

        <div className="grid grid-cols-3 divide-x divide-line border-b border-line">
          {[
            { label: 'Sessions', value: node.session_count, Icon: Timer },
            { label: 'Resources', value: node.resource_count, Icon: BookOpen },
            { label: 'Open tasks', value: node.open_task_count, Icon: ListChecks },
          ].map(({ label, value, Icon }) => {
            const CellIcon = Icon
            return (
              <div key={label} className="flex items-center gap-2.5 px-4 py-3">
                <CellIcon className="size-4 text-faint" strokeWidth={1.8} aria-hidden="true" />
                <div>
                  <p className="text-[15px] font-semibold leading-none text-paper tabular-nums">{value}</p>
                  <p className="mt-1 text-[10px] uppercase tracking-[0.1em] text-faint">{label}</p>
                </div>
              </div>
            )
          })}
        </div>

        <div className="divide-y divide-line">
          <div className="px-5 py-4 sm:px-6">
            <SectionHeading
              title={node.children.length ? `Subtopics · ${node.children.length}` : 'Subtopics'}
              aside={
                <Button size="sm" variant="ghost" onClick={() => setEditState({ mode: 'create', parentId: node.topic_id })}>
                  <Plus className="size-3.5" aria-hidden="true" /> Add child
                </Button>
              }
            />
            {node.children.length ? (
              <div className="flex flex-wrap gap-1.5">
                {node.children.map((child) => (
                  <ButtonLink key={child.topic_id} to={`/topics/${child.topic_id}`} size="sm" className="font-normal">
                    {child.name}
                    <ChevronRight className="size-3 text-faint" aria-hidden="true" />
                  </ButtonLink>
                ))}
              </div>
            ) : (
              <p className="text-[12px] leading-5 text-faint">
                This Topic has no children. Nest related subjects here when the tree needs more structure.
              </p>
            )}
          </div>

          <div className="px-5 py-4 sm:px-6">
            <SectionHeading
              title="Open tasks"
              aside={
                <Button size="sm" variant="ghost" onClick={() => setTaskModal(true)}>
                  <Plus className="size-3.5" aria-hidden="true" /> Add task
                </Button>
              }
            />
            {tasks.isLoading ? (
              <div className="space-y-2">
                <Skeleton className="h-9" />
                <Skeleton className="h-9" />
              </div>
            ) : allOpenTasks.length ? (
              <ul>
                {allOpenTasks.slice(0, 6).map((task) => (
                  <li key={task.task_id} className="flex items-center gap-3 border-b border-line/60 py-2 last:border-0">
                    <button
                      type="button"
                      aria-label={`Complete ${task.title}`}
                      onClick={() => completeTask.mutate(task)}
                      disabled={completeTask.isPending && completeTask.variables?.task_id === task.task_id}
                      className="flex size-4.5 shrink-0 items-center justify-center rounded-[5px] border border-line-strong text-transparent transition-colors hover:border-mint/55 hover:bg-mint/10 hover:text-mint focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-brass/50"
                    >
                      <Check className="size-3" strokeWidth={3} aria-hidden="true" />
                    </button>
                    <span className="min-w-0 flex-1 truncate text-[13px] text-paper">{task.title}</span>
                    <Badge tone={task.priority === 'high' ? 'rose' : task.priority === 'low' ? 'quiet' : 'neutral'}>
                      {task.priority}
                    </Badge>
                  </li>
                ))}
              </ul>
            ) : (
              <p className="text-[12px] leading-5 text-faint">No open tasks. Add one clear next action.</p>
            )}
          </div>

          <div className="px-5 py-4 sm:px-6">
            <SectionHeading
              title="Resources"
              aside={<ButtonLink to={`/resources?topic_id=${node.topic_id}`} size="sm" variant="ghost">View all</ButtonLink>}
            />
            {resources.isLoading ? (
              <Skeleton className="h-16" />
            ) : resources.data?.data.length ? (
              <ul className="space-y-1">
                {resources.data.data.slice(0, 5).map((resource) => (
                  <li key={resource.resource_id} className="flex items-center gap-3 rounded-lg px-1 py-1.5">
                    <BookOpen className="size-3.5 shrink-0 text-faint" strokeWidth={1.8} aria-hidden="true" />
                    <span className="min-w-0 flex-1 truncate text-[13px] text-paper">{resource.title}</span>
                    <span className="text-[10px] text-faint">{RESOURCE_TYPE_LABELS[resource.resource_type] ?? resource.resource_type}</span>
                    {resource.status === 'archived' ? <Badge tone="quiet">Archived</Badge> : null}
                  </li>
                ))}
              </ul>
            ) : (
              <p className="text-[12px] leading-5 text-faint">
                No resources yet. Add a link, book, note or course in Resources.
              </p>
            )}
          </div>

          <div className="px-5 py-4 sm:px-6">
            <SectionHeading
              title="Recent sessions"
              aside={<ButtonLink to="/sessions" size="sm" variant="ghost">All sessions</ButtonLink>}
            />
            {sessions.isLoading ? (
              <Skeleton className="h-16" />
            ) : sessions.data?.data.length ? (
              <ul className="divide-y divide-line/60">
                {sessions.data.data.slice(0, 4).map((session) => (
                  <li key={session.session_id} className="flex items-center gap-3 py-2.5">
                    <span className={cn('size-1.5 rounded-full', session.status === 'active' ? 'bg-brass' : 'bg-mint/70')} aria-hidden="true" />
                    <div className="min-w-0 flex-1">
                      <p className="truncate text-[12px] text-paper">
                        {session.summary ?? session.notes ?? (session.status === 'active' ? 'Active session' : 'Recorded session')}
                      </p>
                      <p className="mt-0.5 text-[10px] text-faint">
                        {formatDate(session.started_at)} · {session.duration_minutes ? formatMinutes(session.duration_minutes) : 'In progress'}
                      </p>
                    </div>
                    <span className="text-[10px] text-faint">{session.resource_count} {pluralize(session.resource_count, 'resource')}</span>
                  </li>
                ))}
              </ul>
            ) : (
              <p className="text-[12px] leading-5 text-faint">No sessions recorded for this Topic.</p>
            )}
          </div>
        </div>
      </section>

      {taskModal ? <TaskFormModal topicId={node.topic_id} onClose={() => setTaskModal(false)} /> : null}
      {editState ? (
        <TopicFormModal
          state={editState}
          nodes={nodes}
          onClose={() => setEditState(null)}
          onSaved={(topic) => {
            setEditState(null)
            if (editState.mode === 'create') navigate(`/topics/${topic.topic_id}`)
          }}
        />
      ) : null}
      <ConfirmDialog
        open={archiveOpen}
        onOpenChange={setArchiveOpen}
        title={`Archive ${node.name}?`}
        description="The Topic leaves the active library, but its history and associations stay."
        confirmLabel="Archive Topic"
        loading={archive.isPending}
        onConfirm={() => archive.mutate()}
      />
    </>
  )
}

export function TopicsPage() {
  const { topicId } = useParams()
  const navigate = useNavigate()
  const queryClient = useQueryClient()
  const [search, setSearch] = useState('')
  const [status, setStatus] = useState<'active' | 'archived'>('active')
  const [modal, setModal] = useState<TopicModalState | null>(null)

  const tree = useQuery({
    queryKey: ['topics', 'tree', status],
    queryFn: () => api.topics.tree({ status }),
  })

  const nodes = tree.data ?? []
  const selected = topicId ? findNode(nodes, topicId) : null
  const first = nodes[0]

  useEffect(() => {
    if (!tree.isLoading && !topicId && first) {
      navigate(`/topics/${first.topic_id}`, { replace: true })
    }
  }, [tree.isLoading, topicId, first, navigate])

  const createRoot = () => setModal({ mode: 'create' })

  return (
    <div>
      <PageHeader
        title="Topics"
        description="One tree for the subjects you study. Select a Topic to see its tasks, resources and sessions."
        actions={
          <Button variant="primary" onClick={createRoot}>
            <Plus className="size-4" aria-hidden="true" /> New topic
          </Button>
        }
      />

      <div className="grid items-start gap-4 lg:grid-cols-[340px_minmax(0,1fr)]">
        {tree.isLoading ? (
          <div className="space-y-2 rounded-2xl border border-line bg-surface/50 p-4">
            {Array.from({ length: 8 }).map((_, index) => (
              <Skeleton key={index} className="h-7" />
            ))}
          </div>
        ) : tree.error ? (
          <div className="rounded-xl border border-rose/25 bg-rose/5 p-4 text-[12px] text-rose">
            {errorMessage(tree.error)}
          </div>
        ) : (
          <TopicTree
            nodes={nodes}
            selectedId={topicId}
            search={search}
            onSearch={setSearch}
            onSelect={(id) => navigate(`/topics/${id}`)}
            status={status}
            onStatus={setStatus}
          />
        )}

        <div>
          {selected ? (
            <TopicDetail node={selected} nodes={nodes} />
          ) : tree.isLoading ? (
            <div className="space-y-3">
              <Skeleton className="h-56" />
              <Skeleton className="h-40" />
            </div>
          ) : (
            <EmptyState
              icon={<Waypoints className="size-5" />}
              title={nodes.length ? 'Select a Topic' : 'Your library is empty'}
              description={
                nodes.length
                  ? 'Choose a Topic in the tree to see its learning context.'
                  : 'Create the first Topic to give your resources, sessions and tasks a home.'
              }
              action={
                <Button variant="primary" onClick={createRoot}>
                  <Plus className="size-4" aria-hidden="true" /> Create a Topic
                </Button>
              }
            />
          )}
        </div>
      </div>

      {modal ? (
        <TopicFormModal
          state={modal}
          nodes={nodes}
          onClose={() => setModal(null)}
          onSaved={(topic) => {
            setModal(null)
            queryClient.invalidateQueries({ queryKey: ['topics'] })
            if (modal.mode === 'create') navigate(`/topics/${topic.topic_id}`)
          }}
        />
      ) : null}

      <div className="mt-8 flex items-center gap-2 border-t border-line pt-4 text-[11px] text-faint">
        <ArrowRight className="size-3.5 text-brass" aria-hidden="true" />
        A Topic is a container for learning, not a promise of progress. Progress appears after real activity.
      </div>
    </div>
  )
}
