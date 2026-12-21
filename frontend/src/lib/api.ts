// Typed HTTP client for the Atlas API.
//
// The backend uses server-side session cookies and a double-submit CSRF
// cookie.  Every unsafe request therefore reads the readable `atlas_csrf`
// cookie and sends the same value in the X-CSRF-Token header.

import type {
  Achievement,
  AiMode,
  AiResponse,
  Continuation,
  Dashboard,
  Gamification,
  LearningPath,
  LearningPathDetail,
  LearningSession,
  LearningTask,
  OnboardingState,
  Paginated,
  PathProgress,
  PreviousDay,
  ProgressOverview,
  Project,
  Resource,
  ResourceDetail,
  Resume,
  SessionDetail,
  Statistics,
  Streak,
  Topic,
  TopicNode,
  TopicProgress,
  User,
  XpRecord,
} from './types'

const API_BASE = (import.meta.env.VITE_API_BASE_URL as string | undefined) ?? '/api/v1'
const CSRF_COOKIE = 'atlas_csrf'

export class ApiError extends Error {
  status: number
  code: string
  details: Array<Record<string, unknown>> | null
  requestId: string

  constructor(
    status: number,
    code: string,
    message: string,
    details: Array<Record<string, unknown>> | null = null,
    requestId = '',
  ) {
    super(message)
    this.name = 'ApiError'
    this.status = status
    this.code = code
    this.details = details
    this.requestId = requestId
  }
}

function readCookie(name: string): string | null {
  if (typeof document === 'undefined') return null
  const prefix = `${name}=`
  const match = document.cookie
    .split(';')
    .map((part) => part.trim())
    .find((part) => part.startsWith(prefix))
  return match ? decodeURIComponent(match.slice(prefix.length)) : null
}

let csrfRequest: Promise<string> | null = null

async function refreshCsrf(): Promise<string> {
  if (!csrfRequest) {
    csrfRequest = fetch(`${API_BASE}/auth/csrf`, {
      credentials: 'include',
      headers: { Accept: 'application/json' },
    })
      .then(async (response) => {
        if (!response.ok) {
          throw new ApiError(response.status, 'csrf_unavailable', 'Cannot start a secure session.')
        }
        const body = (await response.json()) as { csrf_token: string }
        return body.csrf_token
      })
      .finally(() => {
        csrfRequest = null
      })
  }
  return csrfRequest
}

async function ensureCsrf(): Promise<string> {
  return readCookie(CSRF_COOKIE) ?? (await refreshCsrf())
}

interface RequestOptions extends Omit<RequestInit, 'body'> {
  body?: unknown
  idempotencyKey?: string
  retryCsrf?: boolean
}

async function request<T>(path: string, options: RequestOptions = {}): Promise<T> {
  const method = (options.method ?? 'GET').toUpperCase()
  const unsafe = !['GET', 'HEAD', 'OPTIONS'].includes(method)
  const headers = new Headers(options.headers)
  headers.set('Accept', 'application/json')

  if (unsafe) {
    headers.set('X-CSRF-Token', await ensureCsrf())
    if (options.idempotencyKey) headers.set('X-Idempotency-Key', options.idempotencyKey)
  }
  if (options.body !== undefined) headers.set('Content-Type', 'application/json')

  const response = await fetch(`${API_BASE}${path}`, {
    ...options,
    method,
    headers,
    credentials: 'include',
    body: options.body === undefined ? undefined : JSON.stringify(options.body),
  })

  if (response.status === 204) return undefined as T

  const text = await response.text()
  let body: unknown = null
  if (text) {
    try {
      body = JSON.parse(text)
    } catch {
      body = null
    }
  }

  if (!response.ok) {
    if (
      response.status === 403 &&
      (body as { error?: { code?: string } } | null)?.error?.code === 'csrf_failed' &&
      options.retryCsrf !== false
    ) {
      await refreshCsrf()
      return request<T>(path, { ...options, retryCsrf: false })
    }
    const envelope = body as
      | { error?: { code?: string; message?: string; details?: unknown; request_id?: string } }
      | null
    const error = envelope?.error
    throw new ApiError(
      response.status,
      error?.code ?? 'request_failed',
      error?.message ?? `The request failed with status ${response.status}.`,
      Array.isArray(error?.details) ? (error.details as Array<Record<string, unknown>>) : null,
      error?.request_id ?? '',
    )
  }

  return body as T
}

export function queryString(
  params: Record<string, string | number | boolean | null | undefined>,
): string {
  const search = new URLSearchParams()
  for (const [key, value] of Object.entries(params)) {
    if (value === undefined || value === null || value === '') continue
    search.set(key, String(value))
  }
  const encoded = search.toString()
  return encoded ? `?${encoded}` : ''
}

export function newIdempotencyKey(): string {
  if (typeof crypto !== 'undefined' && 'randomUUID' in crypto) return crypto.randomUUID()
  return `atlas-${Date.now()}-${Math.random().toString(36).slice(2)}`
}

export const api = {
  auth: {
    me: () => request<User>('/auth/me'),
    csrf: () => request<{ csrf_token: string }>('/auth/csrf'),
    register: (body: {
      email: string
      password: string
      display_name: string
      timezone: string
    }) => request<User>('/auth/register', { method: 'POST', body }),
    login: (body: { email: string; password: string }) =>
      request<User>('/auth/login', { method: 'POST', body }),
    logout: () => request<void>('/auth/logout', { method: 'POST' }),
    requestReset: (email: string) =>
      request<{ message: string; debug_reset_token?: string | null }>(
        '/auth/password-reset/request',
        { method: 'POST', body: { email } },
      ),
    confirmReset: (token: string, newPassword: string) =>
      request<void>('/auth/password-reset/confirm', {
        method: 'POST',
        body: { token, new_password: newPassword },
      }),
  },
  users: {
    update: (body: Partial<Pick<User, 'display_name' | 'timezone' | 'experience_level' | 'daily_goal_minutes'>>) =>
      request<User>('/users/me', { method: 'PATCH', body }),
  },
  onboarding: {
    get: () => request<OnboardingState>('/onboarding'),
    update: (body: Partial<OnboardingState> & { step?: number }) =>
      request<OnboardingState>('/onboarding', { method: 'PATCH', body }),
    complete: (body: {
      learning_path_name?: string | null
      starter_topics?: Array<{ name: string; description?: string | null }>
      timezone?: string
      daily_goal_minutes?: number
      experience_level?: string
      skip?: boolean
    }) =>
      request<{ completed: boolean; learning_path_id: string | null; topic_ids: string[] }>(
        '/onboarding/complete',
        { method: 'POST', body },
      ),
    skip: () => request<OnboardingState>('/onboarding/skip', { method: 'POST' }),
  },
  topics: {
    list: (params: Record<string, string | number | boolean | null | undefined> = {}) =>
      request<Paginated<Topic>>(`/topics${queryString(params)}`),
    tree: (params: Record<string, string | number | boolean | null | undefined> = {}) =>
      request<TopicNode[]>(`/topics/tree${queryString(params)}`),
    get: (id: string) => request<Topic>(`/topics/${id}`),
    create: (body: { name: string; description?: string | null; parent_topic_id?: string | null }) =>
      request<Topic>('/topics', { method: 'POST', body }),
    update: (
      id: string,
      body: {
        name?: string
        description?: string | null
        parent_topic_id?: string | null
        status?: 'active' | 'archived'
        move_to_root?: boolean
      },
    ) => request<Topic>(`/topics/${id}`, { method: 'PATCH', body }),
    children: (id: string) => request<Topic[]>(`/topics/${id}/children`),
    resources: (id: string, params = {}) =>
      request<Paginated<Resource>>(`/topics/${id}/resources${queryString(params)}`),
    sessions: (id: string, params = {}) =>
      request<Paginated<LearningSession>>(`/topics/${id}/sessions${queryString(params)}`),
    tasks: (id: string) => request<LearningTask[]>(`/topics/${id}/tasks`),
    progress: (id: string) => request<TopicProgress>(`/progress/topics/${id}`),
  },
  paths: {
    list: (params: Record<string, string | number | boolean | null | undefined> = {}) =>
      request<Paginated<LearningPath>>(`/learning-paths${queryString(params)}`),
    get: (id: string) => request<LearningPathDetail>(`/learning-paths/${id}`),
    create: (body: { name: string; description?: string | null; topic_ids?: string[] }) =>
      request<LearningPathDetail>('/learning-paths', { method: 'POST', body }),
    update: (
      id: string,
      body: Partial<Pick<LearningPath, 'name' | 'description' | 'status'>>,
    ) => request<LearningPathDetail>(`/learning-paths/${id}`, { method: 'PATCH', body }),
    remove: (id: string) => request<void>(`/learning-paths/${id}`, { method: 'DELETE' }),
    addTopic: (id: string, topicId: string) =>
      request<LearningPathDetail>(`/learning-paths/${id}/topics`, {
        method: 'POST',
        body: { topic_id: topicId },
      }),
    replaceTopics: (id: string, topicIds: string[]) =>
      request<LearningPathDetail>(`/learning-paths/${id}/topics`, {
        method: 'PUT',
        body: { topic_ids: topicIds },
      }),
    removeTopic: (id: string, topicId: string) =>
      request<void>(`/learning-paths/${id}/topics/${topicId}`, { method: 'DELETE' }),
    progress: (id: string) => request<PathProgress>(`/progress/learning-paths/${id}`),
  },
  resources: {
    list: (params: Record<string, string | number | boolean | null | undefined> = {}) =>
      request<Paginated<Resource>>(`/resources${queryString(params)}`),
    get: (id: string) => request<ResourceDetail>(`/resources/${id}`),
    create: (body: {
      title: string
      description?: string | null
      resource_type: string
      location?: string | null
      topic_ids: string[]
    }) =>
      request<Resource>('/resources', {
        method: 'POST',
        body,
        idempotencyKey: newIdempotencyKey(),
      }),
    update: (
      id: string,
      body: Partial<{
        title: string
        description: string | null
        resource_type: string
        location: string | null
        status: 'active' | 'archived'
        topic_ids: string[]
      }>,
    ) => request<ResourceDetail>(`/resources/${id}`, { method: 'PATCH', body }),
    remove: (id: string) => request<void>(`/resources/${id}`, { method: 'DELETE' }),
    replaceTopics: (id: string, topicIds: string[]) =>
      request<ResourceDetail>(`/resources/${id}/topics`, {
        method: 'PUT',
        body: { topic_ids: topicIds },
      }),
  },
  sessions: {
    list: (params: Record<string, string | number | boolean | null | undefined> = {}) =>
      request<Paginated<LearningSession>>(`/sessions${queryString(params)}`),
    get: (id: string) => request<SessionDetail>(`/sessions/${id}`),
    start: (body: { topic_id: string; notes?: string | null }) =>
      request<SessionDetail>('/sessions', { method: 'POST', body }),
    complete: (
      id: string,
      body: {
        notes?: string | null
        summary?: string | null
        resource_ids?: string[]
        task_ids?: string[]
      },
    ) =>
      request<SessionDetail>(`/sessions/${id}/complete`, {
        method: 'POST',
        body,
        idempotencyKey: newIdempotencyKey(),
      }),
  },
  tasks: {
    list: (params: Record<string, string | number | boolean | null | undefined> = {}) =>
      request<Paginated<LearningTask>>(`/tasks${queryString(params)}`),
    create: (body: {
      topic_id: string
      title: string
      description?: string | null
      priority?: string
      due_at?: string | null
    }) => request<LearningTask>('/tasks', { method: 'POST', body }),
    update: (
      id: string,
      body: Partial<{
        title: string
        description: string | null
        priority: string
        status: string
        due_at: string | null
      }>,
    ) => request<LearningTask>(`/tasks/${id}`, { method: 'PATCH', body }),
    complete: (id: string) =>
      request<LearningTask>(`/tasks/${id}/complete`, {
        method: 'POST',
        body: {},
        idempotencyKey: newIdempotencyKey(),
      }),
    remove: (id: string) => request<void>(`/tasks/${id}`, { method: 'DELETE' }),
  },
  projects: {
    list: (params: Record<string, string | number | boolean | null | undefined> = {}) =>
      request<Paginated<Project>>(`/projects${queryString(params)}`),
    get: (id: string) => request<Project>(`/projects/${id}`),
    create: (body: {
      name: string
      description?: string | null
      status?: string
      topic_ids?: string[]
    }) => request<Project>('/projects', { method: 'POST', body }),
    update: (
      id: string,
      body: Partial<{
        name: string
        description: string | null
        status: string
        topic_ids: string[]
      }>,
    ) => request<Project>(`/projects/${id}`, { method: 'PATCH', body }),
    remove: (id: string) => request<void>(`/projects/${id}`, { method: 'DELETE' }),
    addTopic: (id: string, topicId: string) =>
      request<Project>(`/projects/${id}/topics`, {
        method: 'POST',
        body: { topic_id: topicId },
      }),
    replaceTopics: (id: string, topicIds: string[]) =>
      request<Project>(`/projects/${id}/topics`, {
        method: 'PUT',
        body: { topic_ids: topicIds },
      }),
    removeTopic: (id: string, topicId: string) =>
      request<void>(`/projects/${id}/topics/${topicId}`, { method: 'DELETE' }),
  },
  progress: {
    overview: () => request<ProgressOverview>('/progress'),
  },
  gamification: {
    summary: () => request<Gamification>('/gamification'),
    xp: (params = {}) => request<Paginated<XpRecord>>(`/gamification/xp${queryString(params)}`),
    achievements: () => request<Achievement[]>('/gamification/achievements'),
    streak: () => request<Streak>('/gamification/streak'),
  },
  dashboard: {
    get: () => request<Dashboard>('/dashboard'),
    summary: () => request<{ summary: Dashboard['summary']; streak: Streak; today: string; timezone: string }>('/dashboard/summary'),
    activity: (limit = 10) =>
      request<{ data: Dashboard['recent_activity'] }>(`/dashboard/recent-activity?limit=${limit}`),
    statistics: () => request<{ statistics: Statistics }>('/dashboard/statistics'),
    previousDay: (day?: string) =>
      request<{ previous_day: PreviousDay }>(`/dashboard/previous-day${day ? `?day=${day}` : ''}`),
    lastLearned: () =>
      request<{ last_learned_topic: Dashboard['last_learned_topic'] }>('/dashboard/last-learned-topic'),
    resume: (body: { topic_id?: string; session_id?: string } = {}) =>
      request<Resume>('/dashboard/resume', { method: 'POST', body }),
    history: (params = {}) =>
      request<Paginated<LearningSession>>(`/dashboard/learning-history${queryString(params)}`),
    historyDetail: (id: string) =>
      request<{ session: SessionDetail; topic_progress: number }>(
        `/dashboard/learning-history/${id}`,
      ),
    continuation: (limit = 3) =>
      request<Continuation>(`/dashboard/continuation?limit=${limit}`),
  },
  ai: {
    ask: (mode: AiMode, body: Record<string, unknown>) => {
      const endpoints: Record<AiMode, string> = {
        greeting: '/ai/greeting',
        recap: '/ai/recap',
        explanation: '/ai/explanations',
        'next-steps': '/ai/recommendations/next-steps',
        resources: '/ai/recommendations/resources',
        revision: '/ai/recommendations/revision',
        relationships: '/ai/relationships',
        organization: '/ai/organization/suggestions',
      }
      return request<AiResponse>(endpoints[mode], { method: 'POST', body })
    },
  },
}
