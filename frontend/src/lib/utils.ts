// Small presentation helpers shared by Atlas pages.

import { clsx, type ClassValue } from 'clsx'
import { twMerge } from 'tailwind-merge'

import { ApiError } from './api'

export function cn(...inputs: ClassValue[]): string {
  return twMerge(clsx(inputs))
}

const DATE_OPTS: Intl.DateTimeFormatOptions = {
  month: 'short',
  day: 'numeric',
  year: 'numeric',
}

export function formatDate(value: string | null | undefined, timezone?: string): string {
  if (!value) return '—'
  return new Intl.DateTimeFormat('en-GB', {
    ...DATE_OPTS,
    timeZone: timezone,
  }).format(new Date(value))
}

export function formatDateTime(value: string | null | undefined, timezone?: string): string {
  if (!value) return '—'
  return new Intl.DateTimeFormat('en-GB', {
    ...DATE_OPTS,
    hour: '2-digit',
    minute: '2-digit',
    timeZone: timezone,
  }).format(new Date(value))
}

export function formatClock(value: string | null | undefined, timezone?: string): string {
  if (!value) return '—'
  return new Intl.DateTimeFormat('en-GB', {
    hour: '2-digit',
    minute: '2-digit',
    timeZone: timezone,
  }).format(new Date(value))
}

export function formatLongDay(value: Date | string, timezone?: string): string {
  const date = typeof value === 'string' ? new Date(value) : value
  return new Intl.DateTimeFormat('en-GB', {
    weekday: 'long',
    day: 'numeric',
    month: 'long',
    timeZone: timezone,
  }).format(date)
}

export function formatDayLabel(day: string): string {
  // A calendar day from the API is not an instant.  Format it as UTC noon
  // so the displayed weekday never shifts with the browser timezone.
  return new Intl.DateTimeFormat('en-GB', {
    weekday: 'short',
    day: 'numeric',
    month: 'short',
    timeZone: 'UTC',
  }).format(new Date(`${day}T12:00:00Z`))
}

export function relativeTime(value: string | null | undefined): string {
  if (!value) return '—'
  const deltaSeconds = (new Date(value).getTime() - Date.now()) / 1000
  const formatter = new Intl.RelativeTimeFormat('en', { numeric: 'auto' })
  const ranges: Array<[Intl.RelativeTimeFormatUnit, number]> = [
    ['year', 31_536_000],
    ['month', 2_592_000],
    ['week', 604_800],
    ['day', 86_400],
    ['hour', 3_600],
    ['minute', 60],
    ['second', 1],
  ]
  for (const [unit, size] of ranges) {
    if (Math.abs(deltaSeconds) >= size || unit === 'second') {
      return formatter.format(Math.round(deltaSeconds / size), unit)
    }
  }
  return 'just now'
}

export function formatMinutes(minutes: number): string {
  if (!Number.isFinite(minutes) || minutes <= 0) return '0 min'
  const hours = Math.floor(minutes / 60)
  const rest = Math.round(minutes % 60)
  if (hours && rest) return `${hours} hr ${rest} min`
  if (hours) return `${hours} hr`
  return `${rest} min`
}

export function timezoneLabel(timezone: string): string {
  return timezone.replaceAll('_', ' ')
}

export function localTimezone(): string {
  try {
    return Intl.DateTimeFormat().resolvedOptions().timeZone || 'UTC'
  } catch {
    return 'UTC'
  }
}

let timezoneCache: string[] | null = null

export function timezoneOptions(): string[] {
  if (timezoneCache) return timezoneCache
  const fallback = [
    'UTC',
    'Europe/London',
    'Europe/Berlin',
    'Europe/Paris',
    'America/New_York',
    'America/Chicago',
    'America/Denver',
    'America/Los_Angeles',
    'Asia/Kolkata',
    'Asia/Tokyo',
    'Asia/Singapore',
    'Australia/Sydney',
  ]
  try {
    const supported = (
      Intl as unknown as { supportedValuesOf?: (key: string) => string[] }
    ).supportedValuesOf?.('timeZone')
    timezoneCache = supported?.length ? supported : fallback
  } catch {
    timezoneCache = fallback
  }
  return timezoneCache
}

export function errorMessage(error: unknown): string {
  if (error instanceof ApiError) {
    if (error.details?.length) {
      const first = error.details[0] as { message?: string; field?: string }
      if (first?.message) return first.message
    }
    return error.message
  }
  if (error instanceof Error) return error.message
  return 'Something went wrong. Try again.'
}

export function fieldError(error: unknown, field: string): string | undefined {
  if (!(error instanceof ApiError) || !error.details) return undefined
  const hit = error.details.find((item) => String(item.field ?? '').endsWith(field))
  if (!hit) return undefined
  return typeof hit.message === 'string' ? hit.message : undefined
}

export function initials(name: string): string {
  const parts = name.trim().split(/\s+/).filter(Boolean)
  if (!parts.length) return 'A'
  return parts
    .slice(0, 2)
    .map((part) => part[0]?.toUpperCase() ?? '')
    .join('')
}

export function humanize(value: string): string {
  return value
    .replaceAll('_', ' ')
    .replace(/\b\w/g, (letter) => letter.toUpperCase())
}

export function pluralize(count: number, singular: string, plural?: string): string {
  return count === 1 ? singular : (plural ?? `${singular}s`)
}

export function percent(value: number | null | undefined): number {
  if (value === null || value === undefined || Number.isNaN(value)) return 0
  return Math.max(0, Math.min(100, Math.round(value)))
}

export function todayInputValue(): string {
  return new Date().toISOString().slice(0, 10)
}

export function toDateTimeInput(value: string | null | undefined): string {
  if (!value) return ''
  const date = new Date(value)
  const shifted = new Date(date.getTime() - date.getTimezoneOffset() * 60_000)
  return shifted.toISOString().slice(0, 16)
}

export function dueLabel(value: string | null, timezone?: string): string {
  if (!value) return 'No due date'
  const due = new Date(value).getTime()
  const now = Date.now()
  const days = Math.ceil((due - now) / 86_400_000)
  if (due < now) return `Overdue · ${formatDate(value, timezone)}`
  if (days <= 1) return `Due ${formatClock(value, timezone)}`
  return `Due ${formatDate(value, timezone)}`
}

export const RESOURCE_TYPE_LABELS: Record<string, string> = {
  article: 'Article',
  video: 'Video',
  documentation: 'Documentation',
  book: 'Book',
  pdf: 'PDF',
  course: 'Course',
  repository: 'Repository',
  note: 'Note',
  other: 'Other',
}

export const EXPERIENCE_LABELS: Record<string, string> = {
  beginner: 'Starting out',
  intermediate: 'Building depth',
  advanced: 'Going deep',
}
