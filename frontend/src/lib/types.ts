// Shared API types for the Atlas web client.

export type ISODate = string

export interface Pagination {
  page: number
  page_size: number
  total_items: number
  total_pages: number
}

export interface Paginated<T> {
  data: T[]
  pagination: Pagination
}

export interface User {
  user_id: string
  email: string
  display_name: string
  timezone: string
  experience_level: 'beginner' | 'intermediate' | 'advanced'
  daily_goal_minutes: number
  onboarding_step: number
  onboarding_completed_at: ISODate | null
  created_at: ISODate
  updated_at: ISODate
}

export interface OnboardingState {
  step: number
  completed: boolean
  completed_at: ISODate | null
  experience_level: 'beginner' | 'intermediate' | 'advanced'
  timezone: string
  daily_goal_minutes: number
  suggested_topics: string[]
}

export interface TopicRef {
  topic_id: string
  name: string
}

export interface Topic {
  topic_id: string
  parent_topic_id: string | null
  name: string
  description: string | null
  status: 'active' | 'archived'
  progress_percent: number
  child_count: number
  resource_count: number
  session_count: number
  task_count: number
  open_task_count: number
  last_learned_at: ISODate | null
  created_at: ISODate
  updated_at: ISODate
}

export interface TopicNode extends Topic {
  children: TopicNode[]
}

export interface LearningPath {
  learning_path_id: string
  name: string
  description: string | null
  status: 'active' | 'paused' | 'completed' | 'archived'
  topic_count: number
  progress_percent: number | null
  created_at: ISODate
  updated_at: ISODate
}

export interface LearningPathDetail extends LearningPath {
  topics: Topic[]
}

export interface Resource {
  resource_id: string
  title: string
  description: string | null
  resource_type:
    | 'article'
    | 'video'
    | 'documentation'
    | 'book'
    | 'pdf'
    | 'course'
    | 'repository'
    | 'note'
    | 'other'
  location: string | null
  status: 'active' | 'archived'
  archived_at: ISODate | null
  topic_ids: string[]
  created_at: ISODate
  updated_at: ISODate
}

export interface ResourceDetail extends Resource {
  topics: TopicRef[]
}

export interface LearningTask {
  task_id: string
  topic_id: string
  topic_name: string
  title: string
  description: string | null
  status: 'pending' | 'in_progress' | 'completed'
  priority: 'low' | 'medium' | 'high'
  due_at: ISODate | null
  completed_at: ISODate | null
  archived_at: ISODate | null
  created_at: ISODate
  updated_at: ISODate
}

export interface SessionResourceRef {
  resource_id: string
  title: string
  resource_type: string
  location: string | null
}

export interface SessionTaskRef {
  task_id: string
  title: string
  status: string
}

export interface LearningSession {
  session_id: string
  topic: TopicRef
  status: 'active' | 'completed'
  started_at: ISODate
  ended_at: ISODate | null
  notes: string | null
  summary: string | null
  duration_minutes: number
  resource_count: number
  task_count: number
  created_at: ISODate
  updated_at: ISODate
}

export interface SessionDetail extends LearningSession {
  resources: SessionResourceRef[]
  tasks: SessionTaskRef[]
}

export interface Project {
  project_id: string
  name: string
  description: string | null
  status: 'planning' | 'active' | 'completed' | 'archived'
  topics: TopicRef[]
  created_at: ISODate
  updated_at: ISODate
}

export interface TopicProgress {
  topic_id: string
  topic_name: string
  percent: number
  completed_tasks: number
  total_tasks: number
  completed_sessions: number
  last_activity_at: ISODate | null
  updated_at: ISODate | null
}

export interface ProgressOverview {
  data: TopicProgress[]
  average_percent: number
}

export interface PathTopicProgress {
  topic_id: string
  topic_name: string
  percent: number
  completed_tasks: number
  total_tasks: number
  completed_sessions: number
}

export interface PathProgress {
  learning_path_id: string
  name: string
  status: string
  progress_percent: number | null
  topic_count: number
  topics: PathTopicProgress[]
}

export interface LastLearnedTopic {
  topic: TopicRef
  source_type: string
  session_id: string | null
  completed_at: ISODate
  summary: string | null
  notes: string | null
  duration_minutes: number
  resources: Array<{
    resource_id?: string
    title?: string
    resource_type?: string
    location?: string | null
  }>
  open_task_count: number
}

export interface PreviousDay {
  day: string
  timezone: string
  sessions_completed: number
  tasks_completed: number
  minutes_learned: number
  xp_earned: number
  streak_at_end: number
}

export interface DailyActivity {
  day: string
  sessions: number
  tasks: number
  minutes: number
  xp: number
}

export interface TopTopic {
  topic_id: string
  topic_name: string
  percent: number
  completed_sessions: number
}

export interface Statistics {
  activity_series: DailyActivity[]
  top_topics: TopTopic[]
  total_sessions: number
  total_tasks_completed: number
  total_minutes: number
  total_xp: number
  average_topic_progress: number
}

export interface DashboardSummary {
  topics: number
  learning_paths: number
  active_learning_paths: number
  resources: number
  sessions: number
  sessions_this_week: number
  tasks_open: number
  tasks_overdue: number
  tasks_completed_this_week: number
  projects: number
  active_projects: number
  xp_total: number
  streak_current: number
  streak_longest: number
  daily_goal_minutes: number
  minutes_today: number
}

export interface Activity {
  activity_id: string
  activity_type: string
  title: string
  detail: string | null
  topic_id: string | null
  topic_name: string | null
  occurred_at: ISODate
}

export interface Achievement {
  achievement_id: string
  code: string
  name: string
  description: string
  metric: string
  threshold: number
  xp_reward: number
  earned: boolean
  earned_at: ISODate | null
}

export interface Streak {
  current_length: number
  longest_length: number
  last_activity_date: string | null
}

export interface XpRecord {
  xp_record_id: string
  amount: number
  source: string
  source_id: string
  created_at: ISODate
}

export interface Gamification {
  xp_total: number
  level: number
  xp_into_level: number
  xp_for_next_level: number
  streak: Streak
  achievements: Achievement[]
  recent_xp: XpRecord[]
}

export interface Dashboard {
  greeting: string
  today: string
  timezone: string
  summary: DashboardSummary
  last_learned_topic: LastLearnedTopic | null
  previous_day: PreviousDay
  active_learning_paths: LearningPath[]
  pending_tasks: LearningTask[]
  recent_activity: Activity[]
  streak: Streak
  recent_achievements: Achievement[]
}

export interface Resume {
  topic: Topic
  last_session: SessionDetail | null
  resources: Array<Record<string, unknown>>
  pending_tasks: LearningTask[]
  continuation_note: string
  advisory: boolean
}

export interface Continuation {
  items: Array<{
    topic: TopicRef
    reason: string
    suggested_action: string
    priority: string
  }>
  generated_at: ISODate
  advisory: boolean
}

export interface AiResponse {
  kind: string
  text: string
  source: 'ai' | 'fallback'
  degraded: boolean
  advisory: boolean
  context_summary: string[]
  generated_at: ISODate
}

export type AiMode =
  | 'greeting'
  | 'recap'
  | 'explanation'
  | 'next-steps'
  | 'resources'
  | 'revision'
  | 'relationships'
  | 'organization'

export interface ApiErrorBody {
  error: {
    code: string
    message: string
    details: Array<Record<string, unknown>> | null
    request_id: string
  }
}
