// Learner settings, progress summary and account controls.

import { zodResolver } from '@hookform/resolvers/zod'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import {
  Award,
  Flame,
  LogOut,
  RotateCcw,
  ShieldCheck,
  Sparkles,
  Target,
  UserRound,
} from 'lucide-react'
import { useForm, useWatch } from 'react-hook-form'
import { useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { toast } from 'sonner'
import { z } from 'zod'

import { PageHeader, SectionHeading } from '../components/AppShell'
import {
  Badge,
  Button,
  EmptyState,
  Field,
  Input,
  ProgressBar,
  Select,
  Skeleton,
} from '../components/ui'
import { useAuth } from '../contexts/auth'
import { api } from '../lib/api'
import type { Gamification } from '../lib/types'
import {
  EXPERIENCE_LABELS,
  errorMessage,
  formatDate,
  formatMinutes,
  localTimezone,
  pluralize,
  relativeTime,
  timezoneOptions,
} from '../lib/utils'

const settingsSchema = z.object({
  display_name: z.string().trim().min(1, 'Enter your name.').max(120),
  timezone: z.string().min(1, 'Choose a timezone.'),
  experience_level: z.enum(['beginner', 'intermediate', 'advanced']),
  daily_goal_minutes: z
    .number({ message: 'Enter a number of minutes.' })
    .int('Use whole minutes.')
    .min(5, 'Use at least 5 minutes.')
    .max(480, 'Use no more than 480 minutes.'),
})

type SettingsValues = z.infer<typeof settingsSchema>

const EXPERIENCE_NOTES: Record<SettingsValues['experience_level'], string> = {
  beginner: 'Guidance starts with the basics and builds a steady habit.',
  intermediate: 'Guidance connects familiar ideas and fills the gaps.',
  advanced: 'Guidance focuses on depth, practice and revision.',
}

function ProgressSummary({ data }: { data: Gamification }) {
  const ratio = data.xp_for_next_level
    ? (data.xp_into_level / data.xp_for_next_level) * 100
    : 0
  return (
    <section className="rounded-2xl border border-line bg-surface/50 p-5">
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div>
          <p className="text-[10px] font-medium uppercase tracking-[0.14em] text-faint">Level</p>
          <p className="mt-1 text-[40px] font-semibold leading-none tracking-[-0.05em] text-paper tabular-nums">
            {data.level}
          </p>
          <p className="mt-1.5 text-[12px] text-muted">
            {data.xp_total} XP total · {data.xp_into_level}/{data.xp_for_next_level} XP to the next level
          </p>
        </div>
        <div className="flex gap-2">
          <div className="rounded-lg border border-brass/25 bg-brass/8 px-3 py-2 text-center">
            <Flame className="mx-auto size-3.5 text-brass" aria-hidden="true" />
            <p className="mt-1 text-[16px] font-semibold leading-none text-paper tabular-nums">
              {data.streak.current_length}
            </p>
            <p className="mt-1 text-[9px] uppercase tracking-[0.1em] text-faint">Streak</p>
          </div>
          <div className="rounded-lg border border-line bg-canvas/40 px-3 py-2 text-center">
            <Award className="mx-auto size-3.5 text-faint" aria-hidden="true" />
            <p className="mt-1 text-[16px] font-semibold leading-none text-paper tabular-nums">
              {data.achievements.filter((item) => item.earned).length}
            </p>
            <p className="mt-1 text-[9px] uppercase tracking-[0.1em] text-faint">Earned</p>
          </div>
        </div>
      </div>
      <ProgressBar value={ratio} label="Experience to the next level" className="mt-5" />
    </section>
  )
}

function AchievementsPanel({ data }: { data: Gamification }) {
  return (
    <section className="rounded-2xl border border-line bg-surface/50 p-5">
      <SectionHeading
        title="Milestones"
        aside={<span className="text-[11px] text-faint">{data.achievements.length} defined</span>}
      />
      {data.achievements.length ? (
        <ul className="grid gap-2 sm:grid-cols-2">
          {data.achievements.map((item) => (
            <li
              key={item.achievement_id}
              className={`flex items-start gap-2.5 rounded-lg border px-3 py-2.5 ${
                item.earned ? 'border-brass/25 bg-brass/6' : 'border-line bg-canvas/30 opacity-65'
              }`}
            >
              <span
                className={`flex size-7 shrink-0 items-center justify-center rounded-full border ${
                  item.earned ? 'border-brass/35 text-brass' : 'border-line text-faint'
                }`}
              >
                <Sparkles className="size-3.5" strokeWidth={1.8} aria-hidden="true" />
              </span>
              <div className="min-w-0">
                <p className="truncate text-[12px] font-medium text-paper">{item.name}</p>
                <p className="mt-0.5 text-[10px] leading-4 text-faint">
                  {item.earned ? `Earned ${relativeTime(item.earned_at)}` : item.description}
                </p>
              </div>
            </li>
          ))}
        </ul>
      ) : (
        <p className="text-[12px] text-faint">No Achievements are defined yet.</p>
      )}
    </section>
  )
}

function XpPanel({ data }: { data: Gamification }) {
  return (
    <section className="rounded-2xl border border-line bg-surface/50 p-5">
      <SectionHeading title="Recent XP" />
      {data.recent_xp.length ? (
        <ul className="divide-y divide-line/70">
          {data.recent_xp.slice(0, 8).map((record) => (
            <li key={record.xp_record_id} className="flex items-center justify-between gap-4 py-2">
              <div className="min-w-0">
                <p className="truncate text-[12px] text-paper">{record.source.replaceAll('_', ' ')}</p>
                <p className="mt-0.5 text-[10px] text-faint">{relativeTime(record.created_at)}</p>
              </div>
              <span className="shrink-0 text-[12px] font-semibold text-mint tabular-nums">
                +{record.amount}
              </span>
            </li>
          ))}
        </ul>
      ) : (
        <p className="text-[12px] text-faint">XP appears after a completed Task or Session.</p>
      )}
    </section>
  )
}

export function SettingsPage() {
  const { user } = useAuth()
  const queryClient = useQueryClient()
  const navigate = useNavigate()
  const [formError, setFormError] = useState('')

  const gamification = useQuery<Gamification>({
    queryKey: ['gamification'],
    queryFn: api.gamification.summary,
  })

  const form = useForm<SettingsValues>({
    resolver: zodResolver(settingsSchema),
    values: user
      ? {
          display_name: user.display_name,
          timezone: user.timezone,
          experience_level: user.experience_level,
          daily_goal_minutes: user.daily_goal_minutes,
        }
      : undefined,
    defaultValues: {
      display_name: '',
      timezone: localTimezone(),
      experience_level: 'beginner',
      daily_goal_minutes: 30,
    },
  })

  const selectedExperience = useWatch({
    control: form.control,
    name: 'experience_level',
  })

  const save = useMutation({
    mutationFn: (values: SettingsValues) => api.users.update(values),
    onSuccess: (updated) => {
      queryClient.setQueryData(['me'], updated)
      queryClient.invalidateQueries({ queryKey: ['dashboard'] })
      queryClient.invalidateQueries({ queryKey: ['onboarding'] })
      toast.success('Settings saved.')
      form.reset({
        display_name: updated.display_name,
        timezone: updated.timezone,
        experience_level: updated.experience_level,
        daily_goal_minutes: updated.daily_goal_minutes,
      })
    },
    onError: (cause) => setFormError(errorMessage(cause)),
  })

  const signOut = useMutation({
    mutationFn: api.auth.logout,
    onSuccess: () => {
      queryClient.clear()
      toast.success('Signed out.')
      navigate('/login', { replace: true })
    },
    onError: (cause) => toast.error(errorMessage(cause)),
  })

  if (!user) return null

  return (
    <div>
      <PageHeader
        title="Settings"
        description="The pace, timezone and profile that Atlas uses. Every choice here stays editable."
        actions={
          <Badge tone="quiet">
            <UserRound className="size-3" aria-hidden="true" /> {user.email}
          </Badge>
        }
      />

      <div className="grid items-start gap-4 xl:grid-cols-[minmax(0,1.1fr)_minmax(0,1fr)]">
        <section className="rounded-2xl border border-line bg-surface/50 p-5">
          <SectionHeading
            title="Learner profile"
            aside={<span className="text-[11px] text-faint">Member since {formatDate(user.created_at)}</span>}
          />
          <form
            className="space-y-4"
            onSubmit={form.handleSubmit((values) => {
              setFormError('')
              save.mutate(values)
            })}
          >
            <Field
              label="Display name"
              htmlFor="settings-name"
              error={form.formState.errors.display_name?.message}
            >
              <Input id="settings-name" autoComplete="name" {...form.register('display_name')} />
            </Field>

            <div className="grid gap-4 sm:grid-cols-2">
              <Field label="Timezone" htmlFor="settings-timezone" error={form.formState.errors.timezone?.message}>
                <Select id="settings-timezone" {...form.register('timezone')}>
                  {timezoneOptions().map((zone) => (
                    <option key={zone} value={zone}>
                      {zone.replaceAll('_', ' ')}
                    </option>
                  ))}
                </Select>
              </Field>
              <Field
                label="Daily goal"
                htmlFor="settings-goal"
                hint="From 5 to 480 minutes."
                error={form.formState.errors.daily_goal_minutes?.message}
              >
                <Input
                  id="settings-goal"
                  type="number"
                  min={5}
                  max={480}
                  step={5}
                  {...form.register('daily_goal_minutes', { valueAsNumber: true })}
                />
              </Field>
            </div>

            <Field label="Experience" htmlFor="settings-experience">
              <Select id="settings-experience" {...form.register('experience_level')}>
                {(['beginner', 'intermediate', 'advanced'] as const).map((level) => (
                  <option key={level} value={level}>
                    {EXPERIENCE_LABELS[level]}
                  </option>
                ))}
              </Select>
            </Field>
            <p className="text-[11px] leading-5 text-faint">
              {EXPERIENCE_NOTES[selectedExperience]}
            </p>

            {formError ? (
              <p className="rounded-lg border border-rose/30 bg-rose/10 px-3 py-2 text-[12px] leading-5 text-rose" role="alert">
                {formError}
              </p>
            ) : null}

            <div className="flex flex-wrap items-center justify-between gap-3 border-t border-line pt-4">
              <p className="flex items-center gap-1.5 text-[10px] text-faint">
                <Target className="size-3 text-brass" aria-hidden="true" />
                Today's goal: {formatMinutes(user.daily_goal_minutes)}
              </p>
              <Button type="submit" variant="primary" loading={save.isPending}>
                Save settings
              </Button>
            </div>
          </form>
        </section>

        <div className="space-y-4">
          {gamification.isLoading ? (
            <>
              <Skeleton className="h-40" />
              <Skeleton className="h-56" />
            </>
          ) : gamification.error ? (
            <div className="rounded-xl border border-rose/25 bg-rose/5 p-5 text-[13px] text-rose">
              {errorMessage(gamification.error)}
            </div>
          ) : gamification.data ? (
            <>
              <ProgressSummary data={gamification.data} />
              <XpPanel data={gamification.data} />
            </>
          ) : null}
        </div>
      </div>

      {gamification.data ? (
        <div className="mt-5">
          <AchievementsPanel data={gamification.data} />
        </div>
      ) : null}

      <div className="mt-5 grid gap-4 lg:grid-cols-2">
        <section className="rounded-2xl border border-line bg-surface/50 p-5">
          <SectionHeading title="Account" />
          <dl className="space-y-3">
            <div className="flex items-center justify-between gap-4 border-b border-line/70 pb-3">
              <dt className="text-[12px] text-muted">Email</dt>
              <dd className="truncate text-[12px] font-medium text-paper">{user.email}</dd>
            </div>
            <div className="flex items-center justify-between gap-4 border-b border-line/70 pb-3">
              <dt className="text-[12px] text-muted">Timezone</dt>
              <dd className="text-[12px] font-medium text-paper">{user.timezone.replaceAll('_', ' ')}</dd>
            </div>
            <div className="flex items-center justify-between gap-4">
              <dt className="text-[12px] text-muted">Onboarding</dt>
              <dd className="text-[12px] font-medium text-paper">
                {user.onboarding_completed_at ? `Completed ${formatDate(user.onboarding_completed_at)}` : 'Incomplete'}
              </dd>
            </div>
          </dl>
          <div className="mt-4 flex flex-wrap gap-2 border-t border-line pt-4">
            <Link to="/onboarding">
              <Button size="sm" variant="ghost">
                <RotateCcw className="size-3.5" aria-hidden="true" /> Revisit setup
              </Button>
            </Link>
            <Button
              size="sm"
              variant="danger"
              loading={signOut.isPending}
              onClick={() => signOut.mutate()}
            >
              <LogOut className="size-3.5" aria-hidden="true" /> Sign out
            </Button>
          </div>
        </section>

        <section className="rounded-2xl border border-line bg-surface/50 p-5">
          <SectionHeading title="Privacy and safety" />
          <div className="space-y-3">
            <p className="flex items-start gap-2 text-[12px] leading-5 text-muted">
              <ShieldCheck className="mt-0.5 size-4 shrink-0 text-mint" aria-hidden="true" />
              Your session uses an HttpOnly cookie. Changes need the CSRF token from your browser.
            </p>
            <p className="flex items-start gap-2 text-[12px] leading-5 text-muted">
              <Sparkles className="mt-0.5 size-4 shrink-0 text-brass" aria-hidden="true" />
              AI suggestions are advisory and read-only. Atlas never creates learning records from them.
            </p>
            <p className="flex items-start gap-2 text-[12px] leading-5 text-muted">
              <Award className="mt-0.5 size-4 shrink-0 text-faint" aria-hidden="true" />
              A Topic keeps its history when you archive a Resource, delete a path or delete a Project.
            </p>
          </div>
          <p className="mt-4 border-t border-line pt-3 text-[10px] leading-4 text-faint">
            {user.onboarding_step} onboarding {pluralize(user.onboarding_step, 'step')} recorded ·{' '}
            {formatMinutes(user.daily_goal_minutes)} daily goal
          </p>
        </section>
      </div>

      {!gamification.data && !gamification.isLoading && !gamification.error ? (
        <EmptyState
          className="mt-5"
          icon={<Award className="size-5" />}
          title="No progress summary yet"
          description="Complete a Task or Session to start the XP, streak and Achievement record."
        />
      ) : null}
    </div>
  )
}
