// The AI Mentor: a reading and thinking surface, never an editor.

import { useMutation, useQuery } from '@tanstack/react-query'
import {
  ArrowUpRight,
  Check,
  Compass,
  Copy,
  FolderTree,
  LibraryBig,
  Lightbulb,
  MessageCircle,
  RefreshCw,
  Repeat2,
  ShieldCheck,
  Sparkles,
  Sun,
  Waypoints,
} from 'lucide-react'
import { useMemo, useState } from 'react'
import { Link } from 'react-router-dom'

import { PageHeader, SectionHeading } from '../components/AppShell'
import {
  Badge,
  Button,
  EmptyState,
  Field,
  Select,
  Skeleton,
  Textarea,
} from '../components/ui'
import { api } from '../lib/api'
import type { AiMode, AiResponse } from '../lib/types'
import { cn, errorMessage, humanize, relativeTime } from '../lib/utils'

interface ModeDefinition {
  mode: AiMode
  label: string
  description: string
  icon: typeof Sparkles
  needsQuestion?: boolean
}

const MODES: ModeDefinition[] = [
  {
    mode: 'recap',
    label: 'Recap',
    description: 'Return to what you completed and the thread you left open.',
    icon: RefreshCw,
  },
  {
    mode: 'next-steps',
    label: 'Next step',
    description: 'Get one calm, concrete suggestion from the current context.',
    icon: Compass,
  },
  {
    mode: 'explanation',
    label: 'Explain',
    description: 'Ask a question and get an explanation tied to a Topic.',
    icon: Lightbulb,
    needsQuestion: true,
  },
  {
    mode: 'resources',
    label: 'Find material',
    description: 'Get ideas for the kind of Resource that would help next.',
    icon: LibraryBig,
  },
  {
    mode: 'revision',
    label: 'Revise',
    description: 'Turn old learning into a short revision plan.',
    icon: Repeat2,
  },
  {
    mode: 'relationships',
    label: 'Connect Topics',
    description: 'See where two subjects may meet. Nothing is saved.',
    icon: Waypoints,
  },
  {
    mode: 'organization',
    label: 'Organize',
    description: 'Get suggestions for a clearer Topic tree.',
    icon: FolderTree,
  },
  {
    mode: 'greeting',
    label: 'Orient me',
    description: 'Start with a short, contextual orientation.',
    icon: Sun,
  },
]

interface Exchange {
  id: string
  mode: AiMode
  question: string
  topicName: string | null
  response: AiResponse
  at: string
}

function paragraphs(text: string): string[] {
  return text
    .split(/\n{2,}/)
    .map((part) => part.trim())
    .filter(Boolean)
}

function AnswerCard({ response, question }: { response: AiResponse; question: string }) {
  const [copied, setCopied] = useState(false)

  async function copy() {
    try {
      await navigator.clipboard.writeText(response.text)
      setCopied(true)
      window.setTimeout(() => setCopied(false), 1800)
    } catch {
      // Clipboard access can be blocked. The text remains selectable.
    }
  }

  return (
    <article className="space-y-4">
      <div className="flex flex-wrap items-center gap-2">
        <Badge tone={response.source === 'ai' ? 'brass' : 'sky'}>
          {response.source === 'ai' ? 'AI response' : 'Local fallback'}
        </Badge>
        <Badge tone="quiet">{humanize(response.kind)}</Badge>
        {response.degraded ? <Badge tone="rose">Degraded mode</Badge> : null}
        <span className="text-[10px] text-faint">{relativeTime(response.generated_at)}</span>
        <button
          type="button"
          onClick={copy}
          className="ml-auto inline-flex items-center gap-1.5 rounded-md px-2 py-1 text-[11px] text-faint transition-colors hover:bg-raised hover:text-paper focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-brass/50"
        >
          {copied ? <Check className="size-3.5 text-mint" aria-hidden="true" /> : <Copy className="size-3.5" aria-hidden="true" />}
          {copied ? 'Copied' : 'Copy'}
        </button>
      </div>

      {question ? (
        <p className="rounded-lg border border-line bg-canvas/40 px-3 py-2 text-[12px] leading-5 text-muted">
          {question}
        </p>
      ) : null}

      <div className="space-y-3">
        {paragraphs(response.text).map((part, index) => (
          <p key={index} className="text-[13.5px] leading-7 text-paper/90">
            {part}
          </p>
        ))}
      </div>

      {response.context_summary.length ? (
        <div className="border-t border-line pt-3">
          <p className="text-[10px] font-medium uppercase tracking-[0.14em] text-faint">Context read</p>
          <div className="mt-2 flex flex-wrap gap-1.5">
            {response.context_summary.map((item) => (
              <span
                key={item}
                className="rounded border border-line bg-canvas/35 px-1.5 py-0.5 text-[10px] text-muted"
              >
                {item}
              </span>
            ))}
          </div>
        </div>
      ) : null}

      <p className="flex items-start gap-1.5 border-t border-line pt-3 text-[10px] leading-4 text-faint">
        <ShieldCheck className="mt-0.5 size-3 shrink-0 text-mint" aria-hidden="true" />
        This answer is advisory. Atlas does not save the suggestion, change a Topic or create progress
        from it.
      </p>
    </article>
  )
}

export function MentorPage() {
  const [mode, setMode] = useState<AiMode>('next-steps')
  const [topicId, setTopicId] = useState('')
  const [question, setQuestion] = useState('')
  const [exchanges, setExchanges] = useState<Exchange[]>([])
  const [activeId, setActiveId] = useState<string | null>(null)
  const [error, setError] = useState('')

  const topics = useQuery({
    queryKey: ['topics', 'list', 'active'],
    queryFn: () => api.topics.list({ page_size: 100, status: 'active' }),
  })

  const selectedMode = useMemo(
    () => MODES.find((item) => item.mode === mode) ?? MODES[0],
    [mode],
  )
  const selectedTopic = (topics.data?.data ?? []).find((topic) => topic.topic_id === topicId)

  const ask = useMutation({
    mutationFn: () => {
      const body: Record<string, unknown> = {}
      if (topicId) body.topic_id = topicId
      if (selectedMode.needsQuestion) body.question = question.trim()
      if (mode === 'relationships' && topicId) body.topic_ids = [topicId]
      return api.ai.ask(mode, body)
    },
    onSuccess: (response) => {
      const exchange: Exchange = {
        id: `${Date.now()}-${Math.random().toString(36).slice(2, 7)}`,
        mode,
        question: selectedMode.needsQuestion ? question.trim() : '',
        topicName: selectedTopic?.name ?? null,
        response,
        at: new Date().toISOString(),
      }
      setExchanges((current) => [exchange, ...current].slice(0, 12))
      setActiveId(exchange.id)
    },
    onError: (cause) => setError(errorMessage(cause)),
  })

  const active = exchanges.find((exchange) => exchange.id === activeId) ?? exchanges[0] ?? null

  function submit() {
    if (selectedMode.needsQuestion && question.trim().length < 3) {
      setError('Write a question with at least three characters.')
      return
    }
    setError('')
    ask.mutate()
  }

  return (
    <div>
      <PageHeader
        title="AI Mentor"
        description="A mentor that reads your saved learning and offers a next thought. You keep every decision."
        actions={
          <Badge tone="brass">
            <Sparkles className="size-3" aria-hidden="true" /> Advisory only
          </Badge>
        }
      />

      <div className="grid items-start gap-4 xl:grid-cols-[320px_minmax(0,1fr)]">
        <aside className="space-y-4">
          <section className="rounded-2xl border border-line bg-surface/50 p-4">
            <SectionHeading title="Choose a lens" />
            <div className="grid gap-1.5">
              {MODES.map((item) => {
                const Icon = item.icon
                const activeMode = item.mode === mode
                return (
                  <button
                    key={item.mode}
                    type="button"
                    onClick={() => {
                      setMode(item.mode)
                      setError('')
                    }}
                    aria-pressed={activeMode}
                    className={cn(
                      'flex items-start gap-2.5 rounded-lg border px-2.5 py-2 text-left transition-colors',
                      'focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-brass/50',
                      activeMode
                        ? 'border-brass/40 bg-brass/8'
                        : 'border-transparent hover:border-line hover:bg-raised/60',
                    )}
                  >
                    <Icon
                      className={cn('mt-0.5 size-4 shrink-0', activeMode ? 'text-brass' : 'text-faint')}
                      strokeWidth={1.8}
                      aria-hidden="true"
                    />
                    <span>
                      <span
                        className={cn(
                          'block text-[12px] font-medium',
                          activeMode ? 'text-brass-strong' : 'text-paper',
                        )}
                      >
                        {item.label}
                      </span>
                      <span className="mt-0.5 block text-[10px] leading-4 text-faint">
                        {item.description}
                      </span>
                    </span>
                  </button>
                )
              })}
            </div>
          </section>

          <section className="rounded-xl border border-line bg-canvas/35 p-3.5">
            <p className="flex items-center gap-1.5 text-[11px] font-medium text-muted">
              <ShieldCheck className="size-3.5 text-mint" aria-hidden="true" />
              What the Mentor can see
            </p>
            <p className="mt-1.5 text-[11px] leading-5 text-faint">
              Only your own Topics, Resources, Tasks and completed Sessions. It cannot edit them, award
              XP or create a Task.
            </p>
          </section>
        </aside>

        <section className="space-y-4">
          <div className="rounded-2xl border border-line bg-surface/55 p-4 sm:p-5">
            <div className="flex flex-col gap-3 sm:flex-row sm:items-end">
              <div className="min-w-0 flex-1">
                <Field label="Topic context" htmlFor="mentor-topic" hint="Optional. A focused Topic gives a sharper answer.">
                  <Select
                    id="mentor-topic"
                    value={topicId}
                    onChange={(event) => setTopicId(event.target.value)}
                  >
                    <option value="">Whole learning workspace</option>
                    {(topics.data?.data ?? []).map((topic) => (
                      <option key={topic.topic_id} value={topic.topic_id}>
                        {topic.name}
                      </option>
                    ))}
                  </Select>
                </Field>
              </div>
              <Button
                variant="primary"
                onClick={submit}
                loading={ask.isPending}
                className="shrink-0 sm:mb-0"
              >
                <Sparkles className="size-4" aria-hidden="true" />
                {selectedMode.label}
              </Button>
            </div>

            {selectedMode.needsQuestion ? (
              <div className="mt-4">
                <Field label="Your question" htmlFor="mentor-question" hint="Be specific. Ask about an idea you want to understand.">
                  <Textarea
                    id="mentor-question"
                    value={question}
                    onChange={(event) => setQuestion(event.target.value)}
                    placeholder="Why does a matrix with repeated eigenvalues sometimes fail to be diagonalizable?"
                    rows={3}
                  />
                </Field>
              </div>
            ) : null}

            {selectedTopic ? (
              <p className="mt-3 flex items-center gap-1.5 text-[10px] text-faint">
                <Waypoints className="size-3" aria-hidden="true" /> Focus: {selectedTopic.name} ·{' '}
                {selectedTopic.progress_percent}% Topic progress
                <Link to={`/topics/${selectedTopic.topic_id}`} className="ml-1 text-brass-strong hover:text-brass">
                  Open
                </Link>
              </p>
            ) : null}

            {error ? (
              <p className="mt-3 rounded-lg border border-rose/30 bg-rose/10 px-3 py-2 text-[12px] leading-5 text-rose" role="alert">
                {error}
              </p>
            ) : null}
          </div>

          <div className="min-h-[380px] rounded-2xl border border-line bg-surface/50 p-5">
            {ask.isPending ? (
              <div className="space-y-3" aria-label="The Mentor is reading your context">
                <Skeleton className="h-5 w-40" />
                <Skeleton className="h-4 w-full" />
                <Skeleton className="h-4 w-11/12" />
                <Skeleton className="h-4 w-4/5" />
                <Skeleton className="h-4 w-2/3" />
              </div>
            ) : active ? (
              <AnswerCard response={active.response} question={active.question} />
            ) : (
              <EmptyState
                icon={<MessageCircle className="size-5" />}
                title="Ask for a thought, not a decision."
                description="Pick a lens and send it. The Mentor reads your context, then returns a suggestion you can accept, ignore or rewrite."
                action={
                  <Button variant="primary" onClick={submit}>
                    <Sparkles className="size-4" aria-hidden="true" /> {selectedMode.label}
                  </Button>
                }
                className="border-0 bg-transparent px-0 py-8"
              />
            )}
          </div>

          {exchanges.length ? (
            <section className="rounded-2xl border border-line bg-surface/40 p-4">
              <SectionHeading
                title="This conversation"
                aside={
                  <button
                    type="button"
                    onClick={() => {
                      setExchanges([])
                      setActiveId(null)
                    }}
                    className="text-[11px] text-faint transition-colors hover:text-paper focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-brass/50"
                  >
                    Clear
                  </button>
                }
              />
              <ul className="space-y-1">
                {exchanges.map((exchange) => (
                  <li key={exchange.id}>
                    <button
                      type="button"
                      onClick={() => setActiveId(exchange.id)}
                      className={cn(
                        'flex w-full items-center gap-3 rounded-lg px-2.5 py-2 text-left transition-colors',
                        active?.id === exchange.id ? 'bg-brass/8' : 'hover:bg-raised',
                      )}
                    >
                      <Badge tone="quiet">{humanize(exchange.mode)}</Badge>
                      <span className="min-w-0 flex-1 truncate text-[11px] text-muted">
                        {exchange.question || exchange.topicName || humanize(exchange.mode)}
                      </span>
                      <span className="shrink-0 text-[10px] text-faint">{relativeTime(exchange.at)}</span>
                      <ArrowUpRight className="size-3 shrink-0 text-faint" aria-hidden="true" />
                    </button>
                  </li>
                ))}
              </ul>
            </section>
          ) : null}
        </section>
      </div>

      <p className="mt-6 flex items-center gap-1.5 border-t border-line pt-4 text-[11px] text-faint">
        <ShieldCheck className="size-3.5 text-mint" aria-hidden="true" />
        AI is optional. Atlas still works without an API key by using a small local fallback.
      </p>
    </div>
  )
}
