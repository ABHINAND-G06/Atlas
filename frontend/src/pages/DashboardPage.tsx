// The Dashboard: one calm overview of the learner's current work.

import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import {
  ArrowRight,
  BookOpen,
  Check,
  CheckCircle2,
  Flame,
  LibraryBig,
  ListChecks,
  Play,
  Route,
  Sparkles,
  Timer,
  Waypoints,
} from 'lucide-react'
import { useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import {
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'
import { toast } from 'sonner'

import { PageHeader, SectionHeading } from '../components/AppShell'
import {
  Badge,
  Button,
  ButtonLink,
  EmptyState,
  Modal,
  ProgressBar,
  Skeleton,
  StatusDot,
} from '../components/ui'
import { useAuth } from '../contexts/auth'
import { api } from '../lib/api'
import type { Activity, Dashboard, LearningTask, Resume } from '../lib/types'
import {
  dueLabel,
  errorMessage,
  formatDayLabel,
  formatLongDay,
  formatMinutes,
  humanize,
  percent,
  pluralize,
  relativeTime,
} from '../lib/utils'

function activityIcon(type: string) {
  if (type === 'session_completed') return Timer
  if (type === 'task_completed') return CheckCircle2
  if (type === 'resource_added') return LibraryBig
  return Waypoints
}

function DashboardSkeleton() {
  return (
    <div className="space-y-5" aria-label="Loading dashboard">
      <div className="space-y-2">
        <Skeleton className="h-8 w-72" />
        <Skeleton className="h-4 w-52" />
      </div>
      <div className="grid gap-4 xl:grid-cols-[1.55fr_1fr]">
        <Skeleton className="h-72" />
        <Skeleton className="h-72" />
      </div>
      <Skeleton className="h-20" />
      <div className="grid gap-4 lg:grid-cols-2">
        <Skeleton className="h-64" />
        <Skeleton className="h-64" />
      </div>
    </div>
  )
}

function ContinuePanel({
  data,
  onResume,
}: {
  data: Dashboard
  onResume: () => void
}) {
  const last = data.last_learned_topic
  if (!last) {
    return (
      <section className="relative overflow-hidden rounded-2xl border border-line bg-surface/60 p-5 sm:p-6">
        <div className="pointer-events-none absolute -right-12 -top-14 size-52 rounded-full bg-brass/5 blur-2xl" />
        <div className="relative">
          <Badge tone="quiet">Your next step</Badge>
          <h2 className="mt-3 max-w-md text-[24px] font-semibold leading-tight tracking-[-0.03em] text-paper">
            Start with the subject you keep returning to.
          </h2>
          <p className="mt-2 max-w-lg text-[13px] leading-6 text-muted">
            Create one Topic, add a Resource, and Atlas will keep the next action close.
          </p>
          <div className="mt-5 flex flex-wrap gap-2">
            <ButtonLink to="/topics" variant="primary">
              Create a Topic <ArrowRight className="size-4" aria-hidden="true" />
            </ButtonLink>
            <ButtonLink to="/onboarding">Revisit setup</ButtonLink>
          </div>
        </div>
      </section>
    )
  }

  return (
    <section className="relative overflow-hidden rounded-2xl border border-line bg-surface/60 p-5 sm:p-6">
      <div className="pointer-events-none absolute -right-10 -top-16 size-56 rounded-full bg-brass/6 blur-2xl" />
      <div className="relative">
        <div className="flex flex-wrap items-center gap-2">
          <Badge tone={last.source_type === 'session' ? 'brass' : 'sky'}>
            <StatusDot tone={last.source_type === 'session' ? 'brass' : 'sky'} />
            {last.source_type === 'session' ? 'Last session' : 'Last task'}
          </Badge>
          <span className="text-[11px] text-faint">{relativeTime(last.completed_at)}</span>
        </div>
        <h2 className="mt-3 text-[28px] font-semibold leading-tight tracking-[-0.035em] text-paper sm:text-[32px]">
          {last.topic.name}
        </h2>
        <p className="mt-2 max-w-xl text-[14px] leading-7 text-muted">
          {last.summary ?? last.notes ?? 'You left a learning context here. Continue from the same thread.'}
        </p>
        <div className="mt-5 flex flex-wrap items-center gap-x-5 gap-y-2 text-[12px] text-faint">
          {last.duration_minutes > 0 ? (
            <span className="inline-flex items-center gap-1.5">
              <Timer className="size-3.5" aria-hidden="true" /> {formatMinutes(last.duration_minutes)}
            </span>
          ) : null}
          {last.resources.length ? (
            <span className="inline-flex items-center gap-1.5">
              <BookOpen className="size-3.5" aria-hidden="true" /> {last.resources.length}{' '}
              {pluralize(last.resources.length, 'resource')}
            </span>
          ) : null}
          <span className="inline-flex items-center gap-1.5">
            <ListChecks className="size-3.5" aria-hidden="true" /> {last.open_task_count} open{' '}
            {pluralize(last.open_task_count, 'task')}
          </span>
        </div>
        <div className="mt-6 flex flex-wrap gap-2">
          <Button variant="primary" onClick={onResume}>
            <Play className="size-4" aria-hidden="true" /> Resume learning
          </Button>
          <ButtonLink to={`/topics/${last.topic.topic_id}`}>Open Topic</ButtonLink>
        </div>
      </div>
    </section>
  )
}

function TodayPanel({ data }: { data: Dashboard }) {
  const goal = Math.max(1, data.summary.daily_goal_minutes)
  const done = data.summary.minutes_today
  const yesterday = data.previous_day
  return (
    <section className="rounded-2xl border border-line bg-surface/60 p-5">
      <div className="flex items-start justify-between gap-3">
        <div>
          <h2 className="text-[13px] font-semibold text-paper">Today</h2>
          <p className="mt-0.5 text-[11px] text-faint">{formatLongDay(new Date(), data.timezone)}</p>
        </div>
        <Badge tone={done >= goal ? 'mint' : 'neutral'}>
          {done >= goal ? 'Goal met' : `${percent((done / goal) * 100)}%`}
        </Badge>
      </div>
      <div className="mt-5 flex items-end justify-between gap-4">
        <div>
          <p className="text-[34px] font-semibold leading-none tracking-[-0.04em] text-paper tabular-nums">
            {done}
            <span className="ml-1 text-[13px] font-normal tracking-normal text-faint">/ {goal} min</span>
          </p>
          <p className="mt-2 text-[11px] text-faint">
            {done >= goal ? 'A steady day. Stop while it still feels good.' : `${formatMinutes(goal - done)} left to meet today's goal.`}
          </p>
        </div>
        <div className="flex items-center gap-1.5 rounded-lg border border-line bg-canvas/40 px-2.5 py-1.5">
          <Flame className="size-3.5 text-brass" aria-hidden="true" />
          <span className="text-[12px] font-medium text-paper tabular-nums">{data.streak.current_length}</span>
          <span className="text-[10px] text-faint">day streak</span>
        </div>
      </div>
      <ProgressBar value={(done / goal) * 100} label="Daily learning goal" className="mt-4" />

      <div className="mt-5 border-t border-line pt-4">
        <div className="flex items-center justify-between">
          <p className="text-[11px] font-medium text-muted">Yesterday</p>
          <Link
            to="/sessions"
            className="text-[11px] text-faint transition-colors hover:text-paper focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-brass/50"
          >
            History
          </Link>
        </div>
        <dl className="mt-3 grid grid-cols-2 gap-x-4 gap-y-3">
          {[
            ['Sessions', yesterday.sessions_completed],
            ['Tasks', yesterday.tasks_completed],
            ['Minutes', yesterday.minutes_learned],
            ['XP', yesterday.xp_earned],
          ].map(([label, value]) => (
            <div key={String(label)}>
              <dt className="text-[10px] uppercase tracking-[0.12em] text-faint">{label}</dt>
              <dd className="mt-0.5 text-[15px] font-medium text-paper tabular-nums">{value}</dd>
            </div>
          ))}
        </dl>
      </div>
    </section>
  )
}

function StatStrip({ data }: { data: Dashboard }) {
  const items = [
    { label: 'Active Topics', value: data.summary.topics, icon: Waypoints },
    { label: 'Resources', value: data.summary.resources, icon: LibraryBig },
    { label: 'Open tasks', value: data.summary.tasks_open, icon: ListChecks },
    { label: 'Learning paths', value: data.summary.active_learning_paths, icon: Route },
  ]
  return (
    <section className="grid grid-cols-2 overflow-hidden rounded-xl border border-line bg-surface/45 sm:grid-cols-4">
      {items.map((item, index) => {
        const Icon = item.icon
        return (
          <div
            key={item.label}
            className={`flex items-center gap-3 px-4 py-3.5 ${index % 2 === 1 ? 'border-l border-line' : ''} ${index > 1 ? 'border-t border-line sm:border-t-0' : ''} ${index > 0 ? 'sm:border-l sm:border-line' : ''}`}
          >
            <Icon className="size-4 shrink-0 text-faint" strokeWidth={1.8} aria-hidden="true" />
            <div>
              <p className="text-[17px] font-semibold leading-none text-paper tabular-nums">{item.value}</p>
              <p className="mt-1 text-[10px] uppercase tracking-[0.12em] text-faint">{item.label}</p>
            </div>
          </div>
        )
      })}
    </section>
  )
}

function PathsPanel({ paths }: { paths: Dashboard['active_learning_paths'] }) {
  return (
    <section className="rounded-2xl border border-line bg-surface/50 p-4">
      <SectionHeading
        title="Learning paths in motion"
        aside={
          <Link to="/paths" className="text-[11px] text-faint hover:text-paper">
            All paths
          </Link>
        }
      />
      {paths.length ? (
        <ul className="divide-y divide-line/80">
          {paths.slice(0, 4).map((path) => (
            <li key={path.learning_path_id}>
              <Link
                to={`/paths/${path.learning_path_id}`}
                className="group flex items-center gap-3 py-3 first:pt-0 last:pb-0 focus-visible:outline-none"
              >
                <div className="min-w-0 flex-1">
                  <div className="flex items-center justify-between gap-3">
                    <p className="truncate text-[13px] font-medium text-paper group-hover:text-brass-strong">
                      {path.name}
                    </p>
                    <span className="shrink-0 text-[11px] tabular-nums text-faint">{path.progress_percent ?? 0}%</span>
                  </div>
                  <div className="mt-2 flex items-center gap-2">
                    <ProgressBar value={path.progress_percent ?? 0} label={`${path.name} progress`} className="h-1" />
                    <span className="shrink-0 text-[10px] text-faint">
                      {path.topic_count} {pluralize(path.topic_count, 'topic')}
                    </span>
                  </div>
                </div>
              </Link>
            </li>
          ))}
        </ul>
      ) : (
        <EmptyState
          icon={<Route className="size-5" />}
          title="No active path yet"
          description="Group a few Topics into a path to keep a longer goal visible."
          action={
            <ButtonLink to="/paths" size="sm">
              Build a path <ArrowRight className="size-3.5" />
            </ButtonLink>
          }
        />
      )}
    </section>
  )
}

function TaskRow({
  task,
  onComplete,
  pending,
}: {
  task: LearningTask
  onComplete: () => void
  pending: boolean
}) {
  return (
    <li className="flex items-start gap-3 border-b border-line/70 py-2.5 last:border-0">
      <button
        type="button"
        onClick={onComplete}
        disabled={pending}
        aria-label={`Complete ${task.title}`}
        className="mt-0.5 flex size-4.5 shrink-0 items-center justify-center rounded-[5px] border border-line-strong text-transparent transition-colors hover:border-mint/55 hover:bg-mint/10 hover:text-mint focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-brass/50 disabled:opacity-45"
      >
        <Check className="size-3" strokeWidth={3} aria-hidden="true" />
      </button>
      <div className="min-w-0 flex-1">
        <p className="text-[13px] leading-5 text-paper">{task.title}</p>
        <p className="mt-0.5 flex flex-wrap items-center gap-x-2 text-[10px] text-faint">
          <span>{task.topic_name}</span>
          <span aria-hidden="true">·</span>
          <span className={task.due_at && new Date(task.due_at) < new Date() ? 'text-rose' : ''}>
            {task.due_at ? dueLabel(task.due_at) : 'No due date'}
          </span>
        </p>
      </div>
      <Badge tone={task.priority === 'high' ? 'rose' : task.priority === 'low' ? 'quiet' : 'neutral'}>
        {task.priority}
      </Badge>
    </li>
  )
}

function TasksPanel({
  tasks,
  onComplete,
  pendingId,
}: {
  tasks: LearningTask[]
  onComplete: (task: LearningTask) => void
  pendingId?: string
}) {
  return (
    <section className="rounded-2xl border border-line bg-surface/50 p-4">
      <SectionHeading
        title="Next tasks"
        aside={
          <Link to="/tasks" className="text-[11px] text-faint hover:text-paper">
            All tasks
          </Link>
        }
      />
      {tasks.length ? (
        <ul>
          {tasks.slice(0, 5).map((task) => (
            <TaskRow
              key={task.task_id}
              task={task}
              pending={pendingId === task.task_id}
              onComplete={() => onComplete(task)}
            />
          ))}
        </ul>
      ) : (
        <EmptyState
          icon={<ListChecks className="size-5" />}
          title="No open tasks"
          description="Add one small next action to a Topic and it will appear here."
          action={
            <ButtonLink to="/tasks" size="sm">
              Add a task <ArrowRight className="size-3.5" />
            </ButtonLink>
          }
        />
      )}
    </section>
  )
}

function ActivityPanel({ activity }: { activity: Activity[] }) {
  return (
    <section className="rounded-2xl border border-line bg-surface/50 p-4">
      <SectionHeading
        title="Recent activity"
        aside={
          <Link to="/sessions" className="text-[11px] text-faint hover:text-paper">
            History
          </Link>
        }
      />
      {activity.length ? (
        <ul className="space-y-0.5">
          {activity.slice(0, 6).map((item) => {
            const Icon = activityIcon(item.activity_type)
            return (
              <li key={item.activity_id} className="flex items-start gap-3 py-2">
                <span className="mt-0.5 flex size-7 shrink-0 items-center justify-center rounded-lg border border-line bg-canvas/40 text-faint">
                  <Icon className="size-3.5" strokeWidth={1.8} aria-hidden="true" />
                </span>
                <div className="min-w-0 flex-1">
                  <p className="truncate text-[12px] font-medium text-paper">{item.title}</p>
                  <p className="mt-0.5 truncate text-[11px] text-faint">
                    {item.detail ?? humanize(item.activity_type)}
                    {item.topic_name ? ` · ${item.topic_name}` : ''}
                  </p>
                </div>
                <span className="shrink-0 text-[10px] text-faint">{relativeTime(item.occurred_at)}</span>
              </li>
            )
          })}
        </ul>
      ) : (
        <EmptyState
          icon={<Timer className="size-5" />}
          title="No activity yet"
          description="Complete a Session or Task to start the learning record."
        />
      )}
    </section>
  )
}

function ActivityChart() {
  const stats = useQuery({
    queryKey: ['dashboard', 'statistics'],
    queryFn: api.dashboard.statistics,
    staleTime: 60_000,
  })

  if (stats.isLoading) return <Skeleton className="h-56" />
  if (stats.error) {
    return (
      <section className="rounded-2xl border border-rose/25 bg-rose/5 p-4 text-[12px] text-rose">
        {errorMessage(stats.error)}
      </section>
    )
  }
  const series = stats.data?.statistics.activity_series ?? []
  const totalMinutes = series.reduce((sum, day) => sum + day.minutes, 0)
  return (
    <section className="rounded-2xl border border-line bg-surface/50 p-4">
      <div className="mb-4 flex items-start justify-between gap-4">
        <div>
          <h2 className="text-[13px] font-semibold text-paper">Fourteen-day rhythm</h2>
          <p className="mt-0.5 text-[11px] text-faint">Minutes learned per local day</p>
        </div>
        <Badge tone={totalMinutes ? 'brass' : 'neutral'}>{formatMinutes(totalMinutes)}</Badge>
      </div>
      {totalMinutes ? (
        <div className="h-48 w-full">
          <ResponsiveContainer width="100%" height="100%">
            <BarChart data={series} margin={{ top: 4, right: 0, left: -22, bottom: 0 }}>
              <CartesianGrid vertical={false} stroke="rgba(255,255,255,0.055)" />
              <XAxis
                dataKey="day"
                tickFormatter={(value: string) => formatDayLabel(value).replace(/^\w+, /, '')}
                tick={{ fill: '#8c8880', fontSize: 10 }}
                axisLine={false}
                tickLine={false}
                interval={1}
              />
              <YAxis
                tick={{ fill: '#8c8880', fontSize: 10 }}
                axisLine={false}
                tickLine={false}
                allowDecimals={false}
              />
              <Tooltip
                cursor={{ fill: 'rgba(255,255,255,0.035)' }}
                contentStyle={{
                  background: '#19191c',
                  border: '1px solid #2a2a2e',
                  borderRadius: 10,
                  color: '#f4f1ea',
                  fontSize: 12,
                }}
                labelFormatter={(label) => formatDayLabel(String(label))}
                formatter={(value) => [`${value ?? 0} min`, 'Learned']}
              />
              <Bar dataKey="minutes" fill="#e3b566" radius={[3, 3, 0, 0]} maxBarSize={22} />
            </BarChart>
          </ResponsiveContainer>
        </div>
      ) : (
        <div className="flex h-48 items-center justify-center rounded-xl border border-dashed border-line text-center">
          <div>
            <p className="text-[13px] font-medium text-paper">The chart fills as you learn.</p>
            <p className="mt-1 text-[11px] text-faint">Complete a Session to mark the first day.</p>
          </div>
        </div>
      )}
    </section>
  )
}

function Achievements({ achievements }: { achievements: Dashboard['recent_achievements'] }) {
  return (
    <section className="rounded-2xl border border-line bg-surface/45 p-4">
      <SectionHeading
        title="Milestones"
        aside={<span className="text-[11px] text-faint">{achievements.filter((item) => item.earned).length} earned</span>}
      />
      {achievements.length ? (
        <ul className="flex flex-wrap gap-2">
          {achievements.slice(0, 6).map((item) => (
            <li
              key={item.achievement_id}
              className={`flex min-w-[180px] flex-1 items-center gap-2.5 rounded-lg border px-3 py-2 ${
                item.earned ? 'border-brass/20 bg-brass/6' : 'border-line bg-canvas/30 opacity-65'
              }`}
            >
              <span
                className={`flex size-7 items-center justify-center rounded-full border ${
                  item.earned ? 'border-brass/35 text-brass' : 'border-line text-faint'
                }`}
              >
                <Sparkles className="size-3.5" strokeWidth={1.8} aria-hidden="true" />
              </span>
              <div className="min-w-0">
                <p className="truncate text-[11px] font-medium text-paper">{item.name}</p>
                <p className="truncate text-[10px] text-faint">
                  {item.earned ? `Earned ${relativeTime(item.earned_at)}` : item.description}
                </p>
              </div>
            </li>
          ))}
        </ul>
      ) : (
        <p className="py-3 text-[11px] text-faint">Achievements appear after your first completed learning.</p>
      )}
    </section>
  )
}

export function DashboardPage() {
  const { user } = useAuth()
  const queryClient = useQueryClient()
  const navigate = useNavigate()
  const [resumeOpen, setResumeOpen] = useState(false)
  const [resume, setResume] = useState<Resume | null>(null)

  const dashboard = useQuery<Dashboard>({
    queryKey: ['dashboard'],
    queryFn: api.dashboard.get,
  })

  const resumeMutation = useMutation({
    mutationFn: () => api.dashboard.resume(),
    onSuccess: (result) => {
      setResume(result)
      setResumeOpen(true)
    },
    onError: (cause) => toast.error(errorMessage(cause)),
  })

  const startSession = useMutation({
    mutationFn: (topicId: string) =>
      api.sessions.start({ topic_id: topicId, notes: resume?.continuation_note ?? null }),
    onSuccess: () => {
      setResumeOpen(false)
      queryClient.invalidateQueries({ queryKey: ['dashboard'] })
      queryClient.invalidateQueries({ queryKey: ['sessions'] })
      toast.success('Session started. It is ready in Sessions.')
      navigate('/sessions')
    },
    onError: (cause) => toast.error(errorMessage(cause)),
  })

  const completeTask = useMutation({
    mutationFn: (task: LearningTask) => api.tasks.complete(task.task_id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['dashboard'] })
      queryClient.invalidateQueries({ queryKey: ['tasks'] })
      queryClient.invalidateQueries({ queryKey: ['gamification'] })
      toast.success('Task completed.')
    },
    onError: (cause) => toast.error(errorMessage(cause)),
  })

  if (dashboard.isLoading) return <DashboardSkeleton />
  if (dashboard.error || !dashboard.data) {
    return (
      <div className="rounded-2xl border border-rose/25 bg-rose/5 p-6">
        <h1 className="text-[18px] font-semibold text-paper">The Dashboard did not load.</h1>
        <p className="mt-1 max-w-lg text-[13px] leading-6 text-muted">
          {errorMessage(dashboard.error)}. Check that the API is running, then try again.
        </p>
        <Button className="mt-4" onClick={() => dashboard.refetch()}>
          Try again
        </Button>
      </div>
    )
  }

  const data = dashboard.data
  const firstName = user?.display_name.split(/\s+/)[0] ?? 'there'

  return (
    <div className="space-y-5">
      <PageHeader
        title={`${data.greeting}, ${firstName}.`}
        description={`${formatLongDay(new Date(), data.timezone)} · ${data.timezone.replaceAll('_', ' ')}`}
        actions={
          <>
            <ButtonLink to="/mentor" size="sm">
              <Sparkles className="size-3.5 text-brass" aria-hidden="true" /> Ask the Mentor
            </ButtonLink>
            <ButtonLink to="/sessions" size="sm" variant="primary">
              <Play className="size-3.5" aria-hidden="true" /> Start a session
            </ButtonLink>
          </>
        }
      />

      <div className="grid gap-4 xl:grid-cols-[1.55fr_1fr]">
        <ContinuePanel data={data} onResume={() => resumeMutation.mutate()} />
        <TodayPanel data={data} />
      </div>

      <StatStrip data={data} />

      <div className="grid gap-4 lg:grid-cols-2">
        <PathsPanel paths={data.active_learning_paths} />
        <TasksPanel
          tasks={data.pending_tasks}
          onComplete={(task) => completeTask.mutate(task)}
          pendingId={completeTask.variables?.task_id}
        />
      </div>

      <div className="grid gap-4 lg:grid-cols-[1.15fr_1fr]">
        <ActivityChart />
        <ActivityPanel activity={data.recent_activity} />
      </div>

      <Achievements achievements={data.recent_achievements} />

      <Modal
        open={resumeOpen}
        onOpenChange={(open) => {
          setResumeOpen(open)
          if (!open) setResume(null)
        }}
        title={resume ? `Continue ${resume.topic.name}` : 'Continue learning'}
        description="Advisory context from your saved learning. Nothing changes until you start a Session."
        footer={
          <>
            <Button onClick={() => setResumeOpen(false)}>Close</Button>
            {resume ? (
              <Button
                variant="primary"
                onClick={() => startSession.mutate(resume.topic.topic_id)}
                loading={startSession.isPending}
              >
                <Play className="size-4" aria-hidden="true" /> Start session
              </Button>
            ) : null}
          </>
        }
      >
        {resumeMutation.isPending ? (
          <div className="flex items-center gap-2 text-[13px] text-muted">
            <Skeleton className="size-4 rounded-full" /> Reading saved context…
          </div>
        ) : resume ? (
          <div className="space-y-4">
            <div className="rounded-xl border border-brass/20 bg-brass/6 p-3.5">
              <p className="text-[10px] font-medium uppercase tracking-[0.14em] text-brass">Continuation note</p>
              <p className="mt-1.5 text-[13px] leading-6 text-paper">{resume.continuation_note}</p>
            </div>
            <dl className="grid grid-cols-2 gap-3 text-[12px]">
              <div>
                <dt className="text-faint">Last session</dt>
                <dd className="mt-0.5 text-paper">
                  {resume.last_session ? relativeTime(resume.last_session.ended_at) : 'None recorded'}
                </dd>
              </div>
              <div>
                <dt className="text-faint">Open tasks</dt>
                <dd className="mt-0.5 text-paper">{resume.pending_tasks.length}</dd>
              </div>
            </dl>
            {resume.pending_tasks.length ? (
              <div>
                <p className="text-[11px] font-medium text-muted">Open tasks in this Topic</p>
                <ul className="mt-1.5 space-y-1">
                  {resume.pending_tasks.slice(0, 4).map((task) => (
                    <li key={task.task_id} className="flex items-center gap-2 text-[12px] text-paper">
                      <span className="size-1 rounded-full bg-brass" aria-hidden="true" />
                      {task.title}
                    </li>
                  ))}
                </ul>
              </div>
            ) : null}
            <p className="flex items-center gap-1.5 text-[10px] text-faint">
              <Sparkles className="size-3" aria-hidden="true" /> Advisory context, not a saved change.
            </p>
          </div>
        ) : null}
      </Modal>
    </div>
  )
}
