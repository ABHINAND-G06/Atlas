// Learning Sessions: start a focused block, record context, then complete it.

import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import {
  ArrowRight,
  BookOpen,
  Check,
  Clock,
  ListChecks,
  Play,
  Plus,
  Search,
  Timer,
} from 'lucide-react'
import { useEffect, useMemo, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { toast } from 'sonner'

import { PageHeader, SectionHeading } from '../components/AppShell'
import {
  Badge,
  Button,
  EmptyState,
  Field,
  Input,
  Modal,
  Segmented,
  Select,
  Skeleton,
  Textarea,
} from '../components/ui'
import { api } from '../lib/api'
import type { LearningSession, SessionDetail, Topic } from '../lib/types'
import {
  cn,
  errorMessage,
  formatDateTime,
  formatMinutes,
  pluralize,
  relativeTime,
} from '../lib/utils'

function useElapsed(startedAt: string | null | undefined): number {
  const [now, setNow] = useState(() => Date.now())
  useEffect(() => {
    const timer = window.setInterval(() => setNow(Date.now()), 30_000)
    return () => window.clearInterval(timer)
  }, [])
  if (!startedAt) return 0
  return Math.max(0, Math.floor((now - new Date(startedAt).getTime()) / 60_000))
}

function StartSessionModal({ onClose }: { onClose: () => void }) {
  const queryClient = useQueryClient()
  const [topicId, setTopicId] = useState('')
  const [notes, setNotes] = useState('')
  const [error, setError] = useState('')
  const topics = useQuery({
    queryKey: ['topics', 'list', 'active'],
    queryFn: () => api.topics.list({ page_size: 100, status: 'active' }),
  })

  const start = useMutation({
    mutationFn: () => api.sessions.start({ topic_id: topicId, notes: notes.trim() || null }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['sessions'] })
      queryClient.invalidateQueries({ queryKey: ['dashboard'] })
      toast.success('Session started. The timer belongs to this Topic.')
      onClose()
    },
    onError: (cause) => setError(errorMessage(cause)),
  })

  const list = topics.data?.data ?? []

  return (
    <Modal
      open
      onOpenChange={(open) => {
        if (!open) onClose()
      }}
      title="Start a Learning Session"
      description="Name the Topic you will study. You can record Resources and Tasks when you finish."
      size="sm"
      footer={
        <>
          <Button onClick={onClose} disabled={start.isPending}>
            Cancel
          </Button>
          <Button
            variant="primary"
            loading={start.isPending}
            onClick={() => {
              if (!topicId) {
                setError('Choose a Topic for this Session.')
                return
              }
              setError('')
              start.mutate()
            }}
          >
            <Play className="size-4" aria-hidden="true" /> Start
          </Button>
        </>
      }
    >
      <div className="space-y-4">
        {topics.isLoading ? (
          <Skeleton className="h-10" />
        ) : list.length ? (
          <Field label="Topic" htmlFor="session-topic">
            <Select id="session-topic" value={topicId} onChange={(event) => setTopicId(event.target.value)}>
              <option value="">Choose a Topic</option>
              {list.map((topic) => (
                <option key={topic.topic_id} value={topic.topic_id}>
                  {topic.name}
                </option>
              ))}
            </Select>
          </Field>
        ) : (
          <div className="rounded-lg border border-line bg-canvas/40 p-3 text-[12px] leading-5 text-muted">
            No active Topics. Create a Topic before you start a Session.
          </div>
        )}
        <Field label="Starting note" htmlFor="session-notes" hint="Optional. What do you intend to work on?">
          <Textarea
            id="session-notes"
            value={notes}
            onChange={(event) => setNotes(event.target.value)}
            placeholder="Review eigenvalues, then attempt the odd exercises."
            rows={3}
          />
        </Field>
        {error ? (
          <p className="rounded-lg border border-rose/30 bg-rose/10 px-3 py-2 text-[12px] leading-5 text-rose" role="alert">
            {error}
          </p>
        ) : null}
      </div>
    </Modal>
  )
}

function ActiveSessionCard({ session }: { session: LearningSession }) {
  const elapsed = useElapsed(session.started_at)
  return (
    <section className="relative overflow-hidden rounded-2xl border border-brass/25 bg-brass/5 p-5">
      <div className="pointer-events-none absolute -right-10 -top-14 size-48 rounded-full bg-brass/10 blur-2xl" />
      <div className="relative flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
        <div className="min-w-0">
          <Badge tone="brass">
            <span className="size-1.5 animate-pulse rounded-full bg-brass" aria-hidden="true" />
            Session in progress
          </Badge>
          <h2 className="mt-2.5 text-[24px] font-semibold leading-tight tracking-[-0.03em] text-paper">
            {session.topic.name}
          </h2>
          <p className="mt-1 text-[12px] text-muted">
            Started {formatDateTime(session.started_at)} · {elapsed ? formatMinutes(elapsed) : 'Just now'}
          </p>
          {session.notes ? (
            <p className="mt-2 max-w-xl line-clamp-2 text-[12px] leading-5 text-muted">{session.notes}</p>
          ) : null}
        </div>
        <Link to={`/sessions/${session.session_id}`} className="shrink-0">
          <Button variant="primary">
            <Timer className="size-4" aria-hidden="true" /> Finish session
          </Button>
        </Link>
      </div>
    </section>
  )
}

function SessionRow({ session }: { session: LearningSession }) {
  return (
    <li>
      <Link
        to={`/sessions/${session.session_id}`}
        className="group flex flex-col gap-2.5 px-4 py-3.5 transition-colors hover:bg-raised/60 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-brass/50 sm:flex-row sm:items-center"
      >
        <span
          className={cn(
            'flex size-9 shrink-0 items-center justify-center rounded-lg border',
            session.status === 'active'
              ? 'border-brass/35 bg-brass/10 text-brass'
              : 'border-line bg-canvas/40 text-faint',
          )}
        >
          <Timer className="size-4" strokeWidth={1.8} aria-hidden="true" />
        </span>
        <div className="min-w-0 flex-1">
          <div className="flex flex-wrap items-center gap-2">
            <p className="text-[13px] font-medium text-paper group-hover:text-brass-strong">
              {session.topic.name}
            </p>
            {session.status === 'active' ? <Badge tone="brass">Active</Badge> : null}
          </div>
          <p className="mt-0.5 truncate text-[11px] text-faint">
            {session.summary ?? session.notes ?? 'No note recorded.'}
          </p>
        </div>
        <div className="flex shrink-0 items-center gap-4 text-[10px] text-faint">
          <span className="inline-flex items-center gap-1">
            <Clock className="size-3" aria-hidden="true" />
            {session.duration_minutes ? formatMinutes(session.duration_minutes) : 'Open'}
          </span>
          <span className="inline-flex items-center gap-1">
            <BookOpen className="size-3" aria-hidden="true" /> {session.resource_count}
          </span>
          <span className="inline-flex items-center gap-1">
            <ListChecks className="size-3" aria-hidden="true" /> {session.task_count}
          </span>
          <span>{relativeTime(session.started_at)}</span>
        </div>
      </Link>
    </li>
  )
}

function CheckRow({
  checked,
  onToggle,
  title,
  detail,
}: {
  checked: boolean
  onToggle: () => void
  title: string
  detail?: string
}) {
  return (
    <button
      type="button"
      role="checkbox"
      aria-checked={checked}
      onClick={onToggle}
      className={cn(
        'flex w-full items-start gap-2.5 rounded-lg border px-2.5 py-2 text-left transition-colors',
        'focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-brass/50',
        checked ? 'border-brass/40 bg-brass/8' : 'border-line bg-canvas/35 hover:border-line-strong',
      )}
    >
      <span
        className={cn(
          'mt-0.5 flex size-4 shrink-0 items-center justify-center rounded-[4px] border',
          checked ? 'border-brass/60 bg-brass text-brass-ink' : 'border-line-strong text-transparent',
        )}
        aria-hidden="true"
      >
        <Check className="size-2.5" strokeWidth={3.5} />
      </span>
      <span className="min-w-0">
        <span className="block truncate text-[12px] font-medium text-paper">{title}</span>
        {detail ? <span className="mt-0.5 block truncate text-[10px] text-faint">{detail}</span> : null}
      </span>
    </button>
  )
}

function CompletionPanel({ session }: { session: SessionDetail }) {
  const queryClient = useQueryClient()
  const [notes, setNotes] = useState(session.notes ?? '')
  const [summary, setSummary] = useState(session.summary ?? '')
  const [resourceIds, setResourceIds] = useState<string[]>([])
  const [taskIds, setTaskIds] = useState<string[]>([])
  const [error, setError] = useState('')

  const resources = useQuery({
    queryKey: ['topics', session.topic.topic_id, 'resources', 'session'],
    queryFn: () => api.topics.resources(session.topic.topic_id, { page_size: 100 }),
  })
  const tasks = useQuery({
    queryKey: ['topics', session.topic.topic_id, 'tasks', 'session'],
    queryFn: () => api.topics.tasks(session.topic.topic_id),
  })

  const complete = useMutation({
    mutationFn: () =>
      api.sessions.complete(session.session_id, {
        notes: notes.trim() || null,
        summary: summary.trim() || null,
        resource_ids: resourceIds,
        task_ids: taskIds,
      }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['sessions'] })
      queryClient.invalidateQueries({ queryKey: ['dashboard'] })
      queryClient.invalidateQueries({ queryKey: ['topics'] })
      queryClient.invalidateQueries({ queryKey: ['tasks'] })
      queryClient.invalidateQueries({ queryKey: ['gamification'] })
      toast.success('Session completed. Progress, XP and streak are recorded.')
    },
    onError: (cause) => setError(errorMessage(cause)),
  })

  const openTasks = (tasks.data ?? []).filter((task) => task.status !== 'completed')

  function toggle(id: string, values: string[], setter: (next: string[]) => void) {
    setter(values.includes(id) ? values.filter((item) => item !== id) : [...values, id])
  }

  return (
    <div className="grid gap-5 lg:grid-cols-[1fr_1.1fr]">
      <div className="space-y-5">
        <div className="rounded-xl border border-brass/25 bg-brass/6 p-4">
          <p className="text-[10px] font-medium uppercase tracking-[0.14em] text-brass">Session</p>
          <p className="mt-1.5 text-[17px] font-semibold tracking-[-0.02em] text-paper">
            {session.topic.name}
          </p>
          <p className="mt-1 text-[12px] text-muted">
            Started {formatDateTime(session.started_at)}
            {session.duration_minutes ? ` · ${formatMinutes(session.duration_minutes)}` : ''}
          </p>
        </div>

        <Field label="What did you do?" htmlFor="complete-summary" hint="One or two sentences you will want to read next time.">
          <Textarea
            id="complete-summary"
            value={summary}
            onChange={(event) => setSummary(event.target.value)}
            placeholder="Worked through the first four exercises and cleared the definition of a basis."
            rows={3}
          />
        </Field>
        <Field label="Notes" htmlFor="complete-notes" hint="Optional detail, loose ends or questions.">
          <Textarea
            id="complete-notes"
            value={notes}
            onChange={(event) => setNotes(event.target.value)}
            placeholder="The third proof still feels fragile. Revisit it next session."
            rows={4}
          />
        </Field>

        {error ? (
          <p className="rounded-lg border border-rose/30 bg-rose/10 px-3 py-2 text-[12px] leading-5 text-rose" role="alert">
            {error}
          </p>
        ) : null}

        <Button
          variant="primary"
          size="md"
          className="w-full"
          loading={complete.isPending}
          onClick={() => {
            setError('')
            complete.mutate()
          }}
        >
          <Check className="size-4" aria-hidden="true" /> Complete session
        </Button>
        <p className="text-center text-[10px] leading-4 text-faint">
          Completing a Session records progress and XP once. A repeated request is safe.
        </p>
      </div>

      <div className="space-y-5">
        <div>
          <SectionHeading title={`Resources used · ${resourceIds.length}`} />
          {resources.isLoading ? (
            <Skeleton className="h-24" />
          ) : resources.data?.data.length ? (
            <div className="max-h-52 space-y-1 overflow-y-auto pr-1">
              {resources.data.data.map((resource) => (
                <CheckRow
                  key={resource.resource_id}
                  checked={resourceIds.includes(resource.resource_id)}
                  onToggle={() => toggle(resource.resource_id, resourceIds, setResourceIds)}
                  title={resource.title}
                  detail={resource.resource_type}
                />
              ))}
            </div>
          ) : (
            <p className="rounded-lg border border-dashed border-line px-3 py-4 text-[11px] leading-5 text-faint">
              No Resources in this Topic yet. You can complete the Session without one.
            </p>
          )}
        </div>

        <div>
          <SectionHeading title={`Tasks worked on · ${taskIds.length}`} />
          {tasks.isLoading ? (
            <Skeleton className="h-24" />
          ) : openTasks.length ? (
            <div className="max-h-52 space-y-1 overflow-y-auto pr-1">
              {openTasks.map((task) => (
                <CheckRow
                  key={task.task_id}
                  checked={taskIds.includes(task.task_id)}
                  onToggle={() => toggle(task.task_id, taskIds, setTaskIds)}
                  title={task.title}
                  detail={`${task.priority} priority`}
                />
              ))}
            </div>
          ) : (
            <p className="rounded-lg border border-dashed border-line px-3 py-4 text-[11px] leading-5 text-faint">
              No open Tasks in this Topic. Complete the Session when you are ready.
            </p>
          )}
        </div>
      </div>
    </div>
  )
}

function CompletedDetail({ session }: { session: SessionDetail }) {
  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center gap-2">
        <Badge tone="mint">Completed</Badge>
        <span className="text-[11px] text-faint">
          {formatDateTime(session.started_at)}
          {session.ended_at ? ` → ${formatDateTime(session.ended_at)}` : ''}
        </span>
        <span className="text-[11px] text-faint">· {formatMinutes(session.duration_minutes)}</span>
      </div>
      <div>
        <p className="text-[10px] font-medium uppercase tracking-[0.14em] text-faint">Summary</p>
        <p className="mt-1 text-[13px] leading-6 text-paper">
          {session.summary ?? 'No summary recorded.'}
        </p>
      </div>
      {session.notes ? (
        <div>
          <p className="text-[10px] font-medium uppercase tracking-[0.14em] text-faint">Notes</p>
          <p className="mt-1 whitespace-pre-wrap text-[12px] leading-6 text-muted">{session.notes}</p>
        </div>
      ) : null}
      <div className="grid gap-4 sm:grid-cols-2">
        <div>
          <p className="text-[10px] font-medium uppercase tracking-[0.14em] text-faint">Resources</p>
          {session.resources.length ? (
            <ul className="mt-1.5 space-y-1">
              {session.resources.map((resource) => (
                <li key={resource.resource_id} className="truncate text-[12px] text-paper">
                  {resource.title}
                </li>
              ))}
            </ul>
          ) : (
            <p className="mt-1 text-[12px] text-faint">None recorded.</p>
          )}
        </div>
        <div>
          <p className="text-[10px] font-medium uppercase tracking-[0.14em] text-faint">Tasks</p>
          {session.tasks.length ? (
            <ul className="mt-1.5 space-y-1">
              {session.tasks.map((task) => (
                <li key={task.task_id} className="flex items-center gap-2 text-[12px] text-paper">
                  <span className={cn('size-1.5 rounded-full', task.status === 'completed' ? 'bg-mint' : 'bg-brass')} />
                  <span className="truncate">{task.title}</span>
                </li>
              ))}
            </ul>
          ) : (
            <p className="mt-1 text-[12px] text-faint">None recorded.</p>
          )}
        </div>
      </div>
    </div>
  )
}

export function SessionsPage() {
  const [startOpen, setStartOpen] = useState(false)
  const [status, setStatus] = useState<'all' | 'active' | 'completed'>('all')
  const [topicId, setTopicId] = useState('')
  const [search, setSearch] = useState('')

  const sessions = useQuery({
    queryKey: ['sessions', 'list', status, topicId, search],
    queryFn: () =>
      api.sessions.list({
        page_size: 100,
        status: status === 'all' ? undefined : status,
        topic_id: topicId || undefined,
        q: search || undefined,
      }),
  })
  const topics = useQuery({
    queryKey: ['topics', 'list', 'all'],
    queryFn: () => api.topics.list({ page_size: 100 }),
  })

  const items = sessions.data?.data ?? []
  const active = items.filter((session) => session.status === 'active')
  const completed = items.filter((session) => session.status === 'completed')
  const topicName = useMemo(
    () => (topics.data?.data ?? []).find((topic) => topic.topic_id === topicId)?.name,
    [topics.data, topicId],
  )

  return (
    <div>
      <PageHeader
        title="Sessions"
        description="A Session is one focused block of learning. Complete it to record progress, XP and a continuation note."
        actions={
          <Button variant="primary" onClick={() => setStartOpen(true)}>
            <Plus className="size-4" aria-hidden="true" /> Start session
          </Button>
        }
      />

      {active.length ? (
        <div className="mb-5 space-y-3">
          {active.map((session) => (
            <ActiveSessionCard key={session.session_id} session={session} />
          ))}
        </div>
      ) : null}

      <div className="mb-4 flex flex-col gap-3 rounded-2xl border border-line bg-surface/40 p-3 lg:flex-row lg:items-center">
        <Segmented
          value={status}
          onChange={setStatus}
          label="Filter Sessions"
          options={[
            { value: 'all', label: 'All' },
            { value: 'active', label: 'Active' },
            { value: 'completed', label: 'Completed' },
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
            placeholder="Search notes and summaries"
            aria-label="Search Sessions"
            className="h-9 pl-8 text-[12px]"
          />
        </div>
        <Select
          value={topicId}
          onChange={(event) => setTopicId(event.target.value)}
          aria-label="Filter Sessions by Topic"
          className="h-9 text-[12px] lg:w-52"
        >
          <option value="">All Topics</option>
          {(topics.data?.data ?? []).map((topic: Topic) => (
            <option key={topic.topic_id} value={topic.topic_id}>
              {topic.name}
            </option>
          ))}
        </Select>
      </div>

      {topicName ? (
        <p className="mb-3 text-[11px] text-faint">
          Showing Sessions for <span className="text-brass-strong">{topicName}</span>.
        </p>
      ) : null}

      {sessions.isLoading ? (
        <div className="space-y-2">
          {Array.from({ length: 6 }).map((_, index) => (
            <Skeleton key={index} className="h-16" />
          ))}
        </div>
      ) : sessions.error ? (
        <div className="rounded-xl border border-rose/25 bg-rose/5 p-5 text-[13px] text-rose">
          {errorMessage(sessions.error)}
        </div>
      ) : status === 'active' && !active.length ? (
        <EmptyState
          icon={<Timer className="size-5" />}
          title="No Session in progress"
          description="Start a Session when you sit down to learn. Atlas keeps it open until you complete it."
          action={
            <Button variant="primary" onClick={() => setStartOpen(true)}>
              <Play className="size-4" aria-hidden="true" /> Start a Session
            </Button>
          }
        />
      ) : completed.length || (status === 'all' && items.length) ? (
        <div className="overflow-hidden rounded-2xl border border-line bg-surface/45">
          <ul className="divide-y divide-line">
            {(status === 'all' ? items : completed).map((session) => (
              <SessionRow key={session.session_id} session={session} />
            ))}
          </ul>
        </div>
      ) : (
        <EmptyState
          icon={<Timer className="size-5" />}
          title={search || topicId ? 'No Sessions match these filters' : 'No Sessions yet'}
          description="A completed Session is the smallest honest unit of progress. Start one and return to finish it."
          action={
            <Button variant="primary" onClick={() => setStartOpen(true)}>
              <Play className="size-4" aria-hidden="true" /> Start a Session
            </Button>
          }
        />
      )}

      <p className="mt-4 flex items-center gap-1.5 text-[11px] text-faint">
        <ArrowRight className="size-3.5 text-brass" aria-hidden="true" />
        Session time and engagement feed Topic progress. Completed Tasks carry the larger weight.
      </p>

      {startOpen ? <StartSessionModal onClose={() => setStartOpen(false)} /> : null}
    </div>
  )
}

export function SessionCompletePage() {
  const { sessionId } = useParams()
  const queryClient = useQueryClient()
  const session = useQuery({
    queryKey: ['sessions', 'detail', sessionId],
    queryFn: () => api.sessions.get(sessionId!),
    enabled: Boolean(sessionId),
  })

  const refresh = () => {
    queryClient.invalidateQueries({ queryKey: ['sessions'] })
    queryClient.invalidateQueries({ queryKey: ['dashboard'] })
  }

  if (session.isLoading) {
    return (
      <div className="space-y-4">
        <Skeleton className="h-10 w-64" />
        <Skeleton className="h-96" />
      </div>
    )
  }
  if (session.error || !session.data) {
    return (
      <div className="rounded-2xl border border-rose/25 bg-rose/5 p-6">
        <h1 className="text-[18px] font-semibold text-paper">This Session did not load.</h1>
        <p className="mt-1 text-[13px] leading-6 text-muted">{errorMessage(session.error)}</p>
        <Link to="/sessions" className="mt-4 inline-block">
          <Button>Back to Sessions</Button>
        </Link>
      </div>
    )
  }

  const data = session.data

  return (
    <div>
      <Link
        to="/sessions"
        className="mb-4 inline-flex items-center gap-1.5 text-[12px] text-faint transition-colors hover:text-paper focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-brass/50"
      >
        <ArrowRight className="size-3.5 rotate-180" aria-hidden="true" /> All Sessions
      </Link>
      <PageHeader
        title={data.status === 'active' ? `Finish ${data.topic.name}` : data.topic.name}
        description={
          data.status === 'active'
            ? 'Record the context while it is fresh. Completion creates progress, XP and streak effects once.'
            : 'A completed Session and its recorded learning context.'
        }
      />

      <section className="rounded-2xl border border-line bg-surface/50 p-5 sm:p-6">
        {data.status === 'active' ? (
          <CompletionPanel session={data} />
        ) : (
          <CompletedDetail session={data} />
        )}
      </section>

      {data.status === 'active' ? (
        <div className="mt-4 flex justify-end">
          <Button variant="ghost" onClick={refresh}>
            Refresh context
          </Button>
        </div>
      ) : null}

      <p className="mt-6 text-[11px] leading-5 text-faint">
        {data.status === 'active'
          ? `${data.resource_count} ${pluralize(data.resource_count, 'resource')} and ${data.task_count} ${pluralize(data.task_count, 'task')} already linked.`
          : `Recorded ${formatDateTime(data.ended_at)}.`}
      </p>
    </div>
  )
}
