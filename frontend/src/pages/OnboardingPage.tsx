// First-use onboarding flow for a new Atlas learner.

import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { ArrowLeft, ArrowRight, Check, Plus, Sparkles, X } from 'lucide-react'
import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { toast } from 'sonner'

import { AtlasMark } from '../components/AppShell'
import { Badge, Button, Field, Input, Select } from '../components/ui'
import { useAuth } from '../contexts/auth'
import { api } from '../lib/api'
import type { OnboardingState } from '../lib/types'
import {
  EXPERIENCE_LABELS,
  cn,
  errorMessage,
  formatMinutes,
  localTimezone,
  timezoneOptions,
} from '../lib/utils'

const GOAL_OPTIONS = [15, 20, 30, 45, 60, 90]
const EXPERIENCE_OPTIONS = ['beginner', 'intermediate', 'advanced'] as const
type Experience = (typeof EXPERIENCE_OPTIONS)[number]

const EXPERIENCE_NOTES: Record<Experience, string> = {
  beginner: 'Start with the basics and build a steady habit.',
  intermediate: 'Connect familiar ideas and fill the gaps.',
  advanced: 'Go deeper with focused practice and revision.',
}

const STEP_TITLES = ['Set your pace', 'Choose a starting point', 'Name your first path']

function StepRail({ step }: { step: number }) {
  return (
    <div className="space-y-1">
      {STEP_TITLES.map((title, index) => {
        const state = index < step ? 'done' : index === step ? 'current' : 'next'
        return (
          <div
            key={title}
            className={cn(
              'flex items-start gap-3 rounded-xl px-3 py-3 transition-colors',
              state === 'current' ? 'bg-raised/80' : '',
            )}
          >
            <span
              className={cn(
                'mt-0.5 flex size-6 shrink-0 items-center justify-center rounded-full border text-[11px] font-semibold tabular-nums',
                state === 'done'
                  ? 'border-mint/35 bg-mint/10 text-mint'
                  : state === 'current'
                    ? 'border-brass/45 bg-brass/15 text-brass-strong'
                    : 'border-line text-faint',
              )}
            >
              {state === 'done' ? <Check className="size-3" strokeWidth={3} /> : index + 1}
            </span>
            <div>
              <p className={cn('text-[13px] font-medium', state === 'next' ? 'text-faint' : 'text-paper')}>
                {title}
              </p>
              <p className="mt-0.5 text-[11px] leading-4 text-faint">
                {index === 0
                  ? 'Goal and experience'
                  : index === 1
                    ? 'Timezone and Topics'
                    : 'Optional first Learning Path'}
              </p>
            </div>
          </div>
        )
      })}
    </div>
  )
}

export function OnboardingPage() {
  const { user, refresh } = useAuth()
  const queryClient = useQueryClient()
  const navigate = useNavigate()
  const [step, setStep] = useState(0)
  const [experience, setExperience] = useState<Experience>(
    (user?.experience_level as Experience | undefined) ?? 'beginner',
  )
  const [goal, setGoal] = useState(user?.daily_goal_minutes ?? 30)
  const [timezone, setTimezone] = useState(user?.timezone ?? localTimezone())
  const [topics, setTopics] = useState<string[]>([])
  const [topicDraft, setTopicDraft] = useState('')
  const [pathName, setPathName] = useState('My learning path')
  const [error, setError] = useState('')

  const onboarding = useQuery<OnboardingState>({
    queryKey: ['onboarding'],
    queryFn: api.onboarding.get,
    staleTime: 60_000,
  })

  const complete = useMutation({
    mutationFn: () =>
      api.onboarding.complete({
        learning_path_name: pathName.trim() || null,
        starter_topics: topics.map((name) => ({ name })),
        timezone,
        daily_goal_minutes: goal,
        experience_level: experience,
      }),
    onSuccess: async () => {
      await queryClient.invalidateQueries({ queryKey: ['me'] })
      await refresh()
      queryClient.removeQueries({ queryKey: ['onboarding'] })
      toast.success('Your workspace is ready.')
      navigate('/', { replace: true })
    },
    onError: (cause) => setError(errorMessage(cause)),
  })

  const skip = useMutation({
    mutationFn: api.onboarding.skip,
    onSuccess: async () => {
      await queryClient.invalidateQueries({ queryKey: ['me'] })
      await refresh()
      queryClient.removeQueries({ queryKey: ['onboarding'] })
      toast.success('You can set up Topics later.')
      navigate('/', { replace: true })
    },
    onError: (cause) => setError(errorMessage(cause)),
  })

  const suggestions = onboarding.data?.suggested_topics ?? [
    'Python',
    'Data structures',
    'Linear algebra',
    'World history',
    'Spanish',
    'Machine learning',
  ]

  function addTopic(name: string) {
    const clean = name.trim()
    if (!clean) return
    if (topics.some((item) => item.toLowerCase() === clean.toLowerCase())) {
      setTopicDraft('')
      return
    }
    if (topics.length >= 8) {
      setError('Select no more than eight starter Topics.')
      return
    }
    setTopics((current) => [...current, clean])
    setTopicDraft('')
    setError('')
  }

  function next() {
    if (step === 0 && (goal < 5 || goal > 480)) {
      setError('Choose a daily goal between 5 and 480 minutes.')
      return
    }
    setError('')
    setStep((current) => Math.min(2, current + 1))
  }

  return (
    <div className="min-h-dvh bg-canvas">
      <header className="flex h-16 items-center justify-between border-b border-line px-5 sm:px-8">
        <div className="flex items-center gap-2.5 text-brass">
          <AtlasMark className="size-7" />
          <span className="text-[15px] font-semibold text-paper">Atlas</span>
        </div>
        <button
          type="button"
          onClick={() => skip.mutate()}
          disabled={skip.isPending}
          className="text-[12px] text-faint transition-colors hover:text-paper focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-brass/50 disabled:opacity-50"
        >
          Skip setup
        </button>
      </header>

      <main className="mx-auto grid w-full max-w-[1080px] gap-8 px-5 py-8 sm:px-8 lg:grid-cols-[280px_minmax(0,1fr)] lg:gap-14 lg:py-12">
        <aside>
          <Badge tone="brass" className="mb-4">
            First session
          </Badge>
          <h1 className="text-[26px] font-semibold leading-tight tracking-[-0.03em] text-paper">
            Build a learning space that fits your week.
          </h1>
          <p className="mt-2 text-[13px] leading-6 text-muted">
            This takes about a minute. You can change every choice later in Settings.
          </p>
          <div className="mt-7">
            <StepRail step={step} />
          </div>
          <div className="mt-7 rounded-xl border border-line bg-surface/50 p-3.5">
            <p className="flex items-center gap-2 text-[11px] font-medium text-muted">
              <Sparkles className="size-3.5 text-brass" aria-hidden="true" />
              Your data stays yours
            </p>
            <p className="mt-1.5 text-[11px] leading-5 text-faint">
              Atlas never creates progress without a completed Session or Task. The AI Mentor only reads
              context and suggests next steps.
            </p>
          </div>
        </aside>

        <section className="rounded-2xl border border-line bg-surface/55 p-5 shadow-[0_20px_60px_rgba(0,0,0,0.25)] sm:p-7">
          {step === 0 ? (
            <div className="space-y-7">
              <div>
                <h2 className="text-[19px] font-semibold tracking-[-0.02em] text-paper">
                  How much time feels realistic?
                </h2>
                <p className="mt-1 text-[13px] leading-6 text-muted">
                  Pick a daily goal you can keep on an ordinary day. A smaller goal is easier to sustain.
                </p>
                <div className="mt-4 flex flex-wrap gap-2">
                  {GOAL_OPTIONS.map((minutes) => (
                    <button
                      key={minutes}
                      type="button"
                      onClick={() => setGoal(minutes)}
                      className={cn(
                        'h-9 rounded-lg border px-3 text-[13px] font-medium transition-colors',
                        goal === minutes
                          ? 'border-brass/55 bg-brass/12 text-brass-strong'
                          : 'border-line bg-canvas/40 text-muted hover:border-line-strong hover:text-paper',
                      )}
                    >
                      {minutes} min
                    </button>
                  ))}
                </div>
                <div className="mt-4 max-w-[220px]">
                  <Field label="Exact goal" htmlFor="onboarding-goal" hint="From 5 to 480 minutes.">
                    <Input
                      id="onboarding-goal"
                      type="number"
                      min={5}
                      max={480}
                      value={goal}
                      onChange={(event) => setGoal(Number(event.target.value))}
                    />
                  </Field>
                </div>
              </div>

              <div>
                <h2 className="text-[19px] font-semibold tracking-[-0.02em] text-paper">
                  Where are you now?
                </h2>
                <p className="mt-1 text-[13px] leading-6 text-muted">
                  This changes the wording of guidance, not your access to any feature.
                </p>
                <div className="mt-4 grid gap-2 sm:grid-cols-3">
                  {EXPERIENCE_OPTIONS.map((option) => (
                    <button
                      key={option}
                      type="button"
                      onClick={() => setExperience(option)}
                      className={cn(
                        'rounded-xl border p-3 text-left transition-colors',
                        experience === option
                          ? 'border-brass/45 bg-brass/8'
                          : 'border-line bg-canvas/35 hover:border-line-strong',
                      )}
                    >
                      <span className={cn('text-[13px] font-medium', experience === option ? 'text-brass-strong' : 'text-paper')}>
                        {EXPERIENCE_LABELS[option]}
                      </span>
                      <span className="mt-1 block text-[11px] leading-4 text-faint">{EXPERIENCE_NOTES[option]}</span>
                    </button>
                  ))}
                </div>
              </div>
            </div>
          ) : null}

          {step === 1 ? (
            <div className="space-y-7">
              <div>
                <h2 className="text-[19px] font-semibold tracking-[-0.02em] text-paper">
                  Set your local day.
                </h2>
                <p className="mt-1 text-[13px] leading-6 text-muted">
                  The Previous-Day Snapshot and daily goal use this timezone.
                </p>
                <div className="mt-4 max-w-sm">
                  <Field label="Timezone" htmlFor="onboarding-timezone">
                    <Select
                      id="onboarding-timezone"
                      value={timezone}
                      onChange={(event) => setTimezone(event.target.value)}
                    >
                      {timezoneOptions().map((zone) => (
                        <option key={zone} value={zone}>
                          {zone.replaceAll('_', ' ')}
                        </option>
                      ))}
                    </Select>
                  </Field>
                </div>
              </div>

              <div>
                <h2 className="text-[19px] font-semibold tracking-[-0.02em] text-paper">
                  What will you study first?
                </h2>
                <p className="mt-1 text-[13px] leading-6 text-muted">
                  Add two or three starter Topics. Each one becomes a branch you can grow.
                </p>
                <div className="mt-4 flex flex-wrap gap-2">
                  {suggestions.map((name) => {
                    const selected = topics.includes(name)
                    return (
                      <button
                        key={name}
                        type="button"
                        onClick={() => (selected ? setTopics((current) => current.filter((item) => item !== name)) : addTopic(name))}
                        className={cn(
                          'inline-flex h-8 items-center gap-1.5 rounded-lg border px-2.5 text-[12px] font-medium transition-colors',
                          selected
                            ? 'border-brass/50 bg-brass/12 text-brass-strong'
                            : 'border-line bg-canvas/40 text-muted hover:border-line-strong hover:text-paper',
                        )}
                        aria-pressed={selected}
                      >
                        {selected ? <Check className="size-3" strokeWidth={3} /> : <Plus className="size-3" />}
                        {name}
                      </button>
                    )
                  })}
                </div>

                <div className="mt-4 flex gap-2">
                  <Input
                    value={topicDraft}
                    onChange={(event) => setTopicDraft(event.target.value)}
                    onKeyDown={(event) => {
                      if (event.key === 'Enter') {
                        event.preventDefault()
                        addTopic(topicDraft)
                      }
                    }}
                    placeholder="Add a Topic, such as Organic chemistry"
                    aria-label="Add a starter Topic"
                  />
                  <Button onClick={() => addTopic(topicDraft)} disabled={!topicDraft.trim()}>
                    <Plus className="size-4" aria-hidden="true" /> Add
                  </Button>
                </div>

                {topics.length ? (
                  <div className="mt-3 flex flex-wrap gap-1.5">
                    {topics.map((name) => (
                      <span
                        key={name}
                        className="inline-flex items-center gap-1 rounded-md border border-line bg-raised px-2 py-1 text-[12px] text-paper"
                      >
                        {name}
                        <button
                          type="button"
                          onClick={() => setTopics((current) => current.filter((item) => item !== name))}
                          aria-label={`Remove ${name}`}
                          className="text-faint transition-colors hover:text-rose focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-brass/50"
                        >
                          <X className="size-3" />
                        </button>
                      </span>
                    ))}
                  </div>
                ) : null}
              </div>
            </div>
          ) : null}

          {step === 2 ? (
            <div className="space-y-7">
              <div>
                <h2 className="text-[19px] font-semibold tracking-[-0.02em] text-paper">
                  Name your first Learning Path.
                </h2>
                <p className="mt-1 text-[13px] leading-6 text-muted">
                  Atlas will place your starter Topics in this path. You can add more paths later.
                </p>
                <div className="mt-4 max-w-sm">
                  <Field label="Learning Path name" htmlFor="onboarding-path">
                    <Input
                      id="onboarding-path"
                      value={pathName}
                      onChange={(event) => setPathName(event.target.value)}
                      maxLength={160}
                      placeholder="My learning path"
                    />
                  </Field>
                </div>
              </div>

              <div className="rounded-xl border border-line bg-canvas/35 p-4">
                <p className="text-[11px] font-medium uppercase tracking-[0.14em] text-faint">Review</p>
                <dl className="mt-3 grid gap-3 sm:grid-cols-2">
                  <div>
                    <dt className="text-[11px] text-faint">Daily goal</dt>
                    <dd className="mt-0.5 text-[13px] font-medium text-paper">{formatMinutes(goal)}</dd>
                  </div>
                  <div>
                    <dt className="text-[11px] text-faint">Experience</dt>
                    <dd className="mt-0.5 text-[13px] font-medium text-paper">{EXPERIENCE_LABELS[experience]}</dd>
                  </div>
                  <div>
                    <dt className="text-[11px] text-faint">Timezone</dt>
                    <dd className="mt-0.5 text-[13px] font-medium text-paper">{timezone.replaceAll('_', ' ')}</dd>
                  </div>
                  <div>
                    <dt className="text-[11px] text-faint">Starter Topics</dt>
                    <dd className="mt-0.5 text-[13px] font-medium text-paper">
                      {topics.length ? `${topics.length} selected` : 'None yet'}
                    </dd>
                  </div>
                </dl>
                {topics.length ? (
                  <p className="mt-3 border-t border-line pt-3 text-[12px] leading-5 text-muted">
                    {topics.join(' · ')}
                  </p>
                ) : null}
              </div>
            </div>
          ) : null}

          {error ? (
            <p className="mt-5 rounded-lg border border-rose/30 bg-rose/10 px-3 py-2 text-[12px] leading-5 text-rose" role="alert">
              {error}
            </p>
          ) : null}

          <div className="mt-8 flex items-center justify-between gap-3 border-t border-line pt-5">
            <Button
              variant="ghost"
              onClick={() => setStep((current) => Math.max(0, current - 1))}
              disabled={step === 0 || complete.isPending}
            >
              <ArrowLeft className="size-4" aria-hidden="true" /> Back
            </Button>
            {step < 2 ? (
              <Button variant="primary" onClick={next}>
                Continue <ArrowRight className="size-4" aria-hidden="true" />
              </Button>
            ) : (
              <Button
                variant="primary"
                onClick={() => {
                  setError('')
                  complete.mutate()
                }}
                loading={complete.isPending}
              >
                Enter Atlas <ArrowRight className="size-4" aria-hidden="true" />
              </Button>
            )}
          </div>
        </section>
      </main>
    </div>
  )
}
