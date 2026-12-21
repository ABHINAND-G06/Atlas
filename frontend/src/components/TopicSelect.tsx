// Topic association controls used by learning objects.

import { Check, Search } from 'lucide-react'
import { useMemo, useState } from 'react'

import type { Topic } from '../lib/types'
import { cn } from '../lib/utils'
import { Input } from './ui'

export function TopicMultiSelect({
  topics,
  value,
  onChange,
  label = 'Topics',
  hint = 'Select at least one Topic.',
  emptyText = 'Create a Topic first.',
}: {
  topics: Topic[]
  value: string[]
  onChange: (next: string[]) => void
  label?: string
  hint?: string
  emptyText?: string
}) {
  const [query, setQuery] = useState('')
  const filtered = useMemo(() => {
    const term = query.trim().toLowerCase()
    if (!term) return topics
    return topics.filter((topic) => topic.name.toLowerCase().includes(term))
  }, [query, topics])

  function toggle(id: string) {
    onChange(value.includes(id) ? value.filter((item) => item !== id) : [...value, id])
  }

  return (
    <div className="space-y-1.5">
      <div className="flex items-center justify-between gap-2">
        <span className="text-[13px] font-medium text-paper">{label}</span>
        <span className="text-[11px] tabular-nums text-faint">{value.length} selected</span>
      </div>
      {topics.length > 7 ? (
        <div className="relative">
          <Search
            className="pointer-events-none absolute left-3 top-1/2 size-3.5 -translate-y-1/2 text-faint"
            aria-hidden="true"
          />
          <Input
            value={query}
            onChange={(event) => setQuery(event.target.value)}
            placeholder="Filter Topics"
            className="h-9 pl-8 text-[13px]"
            aria-label="Filter Topics"
          />
        </div>
      ) : null}
      <div
        className="max-h-48 space-y-0.5 overflow-y-auto rounded-lg border border-line bg-canvas/45 p-1"
        role="group"
        aria-label={label}
      >
        {filtered.length ? (
          filtered.map((topic) => {
            const selected = value.includes(topic.topic_id)
            return (
              <button
                key={topic.topic_id}
                type="button"
                role="checkbox"
                aria-checked={selected}
                onClick={() => toggle(topic.topic_id)}
                className={cn(
                  'flex w-full items-center gap-2.5 rounded-md px-2 py-1.5 text-left text-[13px] transition-colors',
                  'focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-brass/50',
                  selected ? 'bg-brass/10 text-paper' : 'text-muted hover:bg-raised hover:text-paper',
                )}
              >
                <span
                  className={cn(
                    'flex size-4 shrink-0 items-center justify-center rounded-[4px] border',
                    selected
                      ? 'border-brass/60 bg-brass text-brass-ink'
                      : 'border-line-strong text-transparent',
                  )}
                  aria-hidden="true"
                >
                  <Check className="size-2.5" strokeWidth={3.5} />
                </span>
                <span className="min-w-0 flex-1 truncate">{topic.name}</span>
                {topic.status === 'archived' ? (
                  <span className="text-[10px] uppercase tracking-wide text-faint">Archived</span>
                ) : null}
              </button>
            )
          })
        ) : (
          <p className="px-2 py-3 text-[12px] text-faint">{topics.length ? 'No Topic matches.' : emptyText}</p>
        )}
      </div>
      <p className="text-xs leading-5 text-faint">{hint}</p>
    </div>
  )
}
