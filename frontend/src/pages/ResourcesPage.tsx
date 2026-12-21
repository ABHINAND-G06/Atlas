// Resource library: collected material attached to one or more Topics.

import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import {
  Archive,
  BookOpen,
  ExternalLink,
  FileCode2,
  FileText,
  GraduationCap,
  Library,
  Plus,
  RotateCcw,
  Search,
  StickyNote,
  Video,
} from 'lucide-react'
import { useMemo, useState } from 'react'
import { useSearchParams } from 'react-router-dom'
import { toast } from 'sonner'

import { PageHeader } from '../components/AppShell'
import { TopicMultiSelect } from '../components/TopicSelect'
import {
  Badge,
  Button,
  ConfirmDialog,
  EmptyState,
  Field,
  IconButton,
  Input,
  Modal,
  Segmented,
  Select,
  Skeleton,
  Textarea,
} from '../components/ui'
import { api } from '../lib/api'
import type { Resource, ResourceDetail, Topic } from '../lib/types'
import {
  RESOURCE_TYPE_LABELS,
  cn,
  errorMessage,
  formatDate,
  pluralize,
  relativeTime,
} from '../lib/utils'

const RESOURCE_TYPES = [
  'article',
  'video',
  'documentation',
  'book',
  'pdf',
  'course',
  'repository',
  'note',
  'other',
]

function typeIcon(type: string) {
  if (type === 'video') return Video
  if (type === 'book') return BookOpen
  if (type === 'course') return GraduationCap
  if (type === 'repository') return FileCode2
  if (type === 'note') return StickyNote
  if (type === 'documentation') return Library
  return FileText
}

function ResourceFormModal({
  resource,
  topics,
  onClose,
}: {
  resource?: ResourceDetail
  topics: Topic[]
  onClose: () => void
}) {
  const queryClient = useQueryClient()
  const editing = Boolean(resource)
  const [title, setTitle] = useState(resource?.title ?? '')
  const [type, setType] = useState<string>(resource?.resource_type ?? 'article')
  const [location, setLocation] = useState(resource?.location ?? '')
  const [description, setDescription] = useState(resource?.description ?? '')
  const [topicIds, setTopicIds] = useState<string[]>(
    resource?.topics.map((topic) => topic.topic_id) ?? [],
  )
  const [error, setError] = useState('')

  const save = useMutation({
    mutationFn: () =>
      editing
        ? api.resources.update(resource!.resource_id, {
            title,
            resource_type: type,
            location: location.trim() || null,
            description: description.trim() || null,
            topic_ids: topicIds,
          })
        : api.resources.create({
            title,
            resource_type: type,
            location: location.trim() || null,
            description: description.trim() || null,
            topic_ids: topicIds,
          }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['resources'] })
      queryClient.invalidateQueries({ queryKey: ['topics'] })
      queryClient.invalidateQueries({ queryKey: ['dashboard'] })
      toast.success(editing ? 'Resource updated.' : 'Resource added.')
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
      title={editing ? 'Edit Resource' : 'Add a Resource'}
      description={
        editing
          ? 'Change the details or the Topics this Resource belongs to.'
          : 'A Resource is a link, book, note, video or course you want to find again.'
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
              if (!title.trim()) {
                setError('Enter a Resource title.')
                return
              }
              if (!topicIds.length) {
                setError('Select at least one Topic.')
                return
              }
              setError('')
              save.mutate()
            }}
          >
            {editing ? 'Save changes' : 'Add Resource'}
          </Button>
        </>
      }
    >
      <div className="space-y-4">
        <Field label="Title" htmlFor="resource-title">
          <Input
            id="resource-title"
            value={title}
            onChange={(event) => setTitle(event.target.value)}
            placeholder="The Feynman Lectures on Physics"
            autoFocus
            maxLength={240}
          />
        </Field>
        <div className="grid gap-3 sm:grid-cols-2">
          <Field label="Type" htmlFor="resource-type">
            <Select id="resource-type" value={type} onChange={(event) => setType(event.target.value)}>
              {RESOURCE_TYPES.map((item) => (
                <option key={item} value={item}>
                  {RESOURCE_TYPE_LABELS[item]}
                </option>
              ))}
            </Select>
          </Field>
          <Field label="Location" htmlFor="resource-location" hint="Optional URL or place.">
            <Input
              id="resource-location"
              value={location}
              onChange={(event) => setLocation(event.target.value)}
              placeholder="https://example.com/reading"
              maxLength={2048}
            />
          </Field>
        </div>
        <Field label="Description" htmlFor="resource-description" hint="Optional. Note why this material matters.">
          <Textarea
            id="resource-description"
            value={description}
            onChange={(event) => setDescription(event.target.value)}
            rows={3}
            placeholder="Chapters 3 and 4 give the clearest explanation of the topic."
          />
        </Field>
        <TopicMultiSelect
          topics={topics}
          value={topicIds}
          onChange={setTopicIds}
          label="Topics"
          hint="A Resource must belong to at least one Topic."
        />
        {error ? (
          <p className="rounded-lg border border-rose/30 bg-rose/10 px-3 py-2 text-[12px] leading-5 text-rose" role="alert">
            {error}
          </p>
        ) : null}
      </div>
    </Modal>
  )
}

export function ResourcesPage() {
  const queryClient = useQueryClient()
  const [searchParams, setSearchParams] = useSearchParams()
  const topicFilter = searchParams.get('topic_id') ?? ''
  const [query, setQuery] = useState('')
  const [type, setType] = useState<string>('')
  const [archivedView, setArchivedView] = useState<'active' | 'all' | 'archived'>('active')
  const [modal, setModal] = useState<{ resource?: ResourceDetail } | null>(null)
  const [pendingEdit, setPendingEdit] = useState<string | null>(null)
  const [archiveTarget, setArchiveTarget] = useState<Resource | null>(null)

  const topics = useQuery({
    queryKey: ['topics', 'list', 'all'],
    queryFn: () => api.topics.list({ page_size: 100 }),
  })

  const resources = useQuery({
    queryKey: ['resources', 'list', query, type, archivedView, topicFilter],
    queryFn: () =>
      api.resources.list({
        page_size: 100,
        q: query || undefined,
        resource_type: type || undefined,
        topic_id: topicFilter || undefined,
        include_archived: archivedView === 'all',
        status: archivedView === 'archived' ? 'archived' : undefined,
      }),
  })

  const resourcesById = useQuery({
    queryKey: ['resources', 'details', resources.data?.data.map((item) => item.resource_id).join(',')],
    queryFn: async () => {
      const entries = await Promise.all(
        (resources.data?.data ?? []).map(async (item) => [item.resource_id, await api.resources.get(item.resource_id)] as const),
      )
      return new Map(entries)
    },
    enabled: Boolean(resources.data?.data.length),
  })

  const topicMap = useMemo(() => {
    const map = new Map<string, Topic>()
    for (const topic of topics.data?.data ?? []) map.set(topic.topic_id, topic)
    return map
  }, [topics.data])

  const archive = useMutation({
    mutationFn: async (resource: Resource) => {
      if (resource.status === 'archived') {
        await api.resources.update(resource.resource_id, { status: 'active' })
        return
      }
      await api.resources.remove(resource.resource_id)
    },
    onSuccess: (_result, resource) => {
      queryClient.invalidateQueries({ queryKey: ['resources'] })
      queryClient.invalidateQueries({ queryKey: ['topics'] })
      queryClient.invalidateQueries({ queryKey: ['sessions'] })
      toast.success(resource.status === 'archived' ? 'Resource restored.' : 'Resource archived.'
      )
      setArchiveTarget(null)
    },
    onError: (cause) => toast.error(errorMessage(cause)),
  })

  async function openEdit(resource: Resource) {
    setPendingEdit(resource.resource_id)
    try {
      const detail = await api.resources.get(resource.resource_id)
      setModal({ resource: detail })
    } catch (cause) {
      toast.error(errorMessage(cause))
    } finally {
      setPendingEdit(null)
    }
  }

  const list = resources.data?.data ?? []
  const filterTopic = topicFilter ? topicMap.get(topicFilter) : null

  return (
    <div>
      <PageHeader
        title="Resources"
        description="Every link, book, note and course in one place, tied to the Topics it serves."
        actions={
          <Button variant="primary" onClick={() => setModal({})}>
            <Plus className="size-4" aria-hidden="true" /> Add resource
          </Button>
        }
      />

      <div className="mb-4 flex flex-col gap-3 rounded-2xl border border-line bg-surface/40 p-3 sm:flex-row sm:items-center">
        <div className="relative flex-1">
          <Search
            className="pointer-events-none absolute left-3 top-1/2 size-3.5 -translate-y-1/2 text-faint"
            aria-hidden="true"
          />
          <Input
            value={query}
            onChange={(event) => setQuery(event.target.value)}
            placeholder="Search titles"
            aria-label="Search Resources"
            className="h-9 pl-8 text-[12px]"
          />
        </div>
        <Select
          value={type}
          onChange={(event) => setType(event.target.value)}
          aria-label="Filter by Resource type"
          className="h-9 w-full text-[12px] sm:w-44"
        >
          <option value="">All types</option>
          {RESOURCE_TYPES.map((item) => (
            <option key={item} value={item}>
              {RESOURCE_TYPE_LABELS[item]}
            </option>
          ))}
        </Select>
        <Segmented
          value={archivedView}
          onChange={setArchivedView}
          label="Resource lifecycle filter"
          options={[
            { value: 'active', label: 'Active' },
            { value: 'all', label: 'All' },
            { value: 'archived', label: 'Archived' },
          ]}
        />
      </div>

      {filterTopic ? (
        <div className="mb-3 flex items-center gap-2">
          <span className="text-[11px] text-faint">Filtered to</span>
          <Badge tone="brass">
            {filterTopic.name}
            <button
              type="button"
              aria-label="Clear Topic filter"
              onClick={() => setSearchParams({})}
              className="ml-0.5 text-brass transition-colors hover:text-paper focus-visible:outline-none"
            >
              ×
            </button>
          </Badge>
        </div>
      ) : null}

      {resources.isLoading ? (
        <div className="space-y-2">
          {Array.from({ length: 6 }).map((_, index) => (
            <Skeleton key={index} className="h-16" />
          ))}
        </div>
      ) : resources.error ? (
        <div className="rounded-xl border border-rose/25 bg-rose/5 p-5 text-[13px] text-rose">
          {errorMessage(resources.error)}
        </div>
      ) : list.length ? (
        <ul className="overflow-hidden rounded-2xl border border-line bg-surface/45">
          {list.map((resource) => {
            const Icon = typeIcon(resource.resource_type)
            const detail = resourcesById.data?.get(resource.resource_id)
            return (
              <li
                key={resource.resource_id}
                className={cn(
                  'group flex flex-col gap-3 border-b border-line px-4 py-3.5 last:border-0 sm:flex-row sm:items-center',
                  resource.status === 'archived' ? 'opacity-65' : '',
                )}
              >
                <span className="flex size-9 shrink-0 items-center justify-center rounded-lg border border-line bg-canvas/45 text-faint">
                  <Icon className="size-4" strokeWidth={1.8} aria-hidden="true" />
                </span>
                <div className="min-w-0 flex-1">
                  <div className="flex flex-wrap items-center gap-2">
                    <p className="text-[13px] font-medium text-paper">{resource.title}</p>
                    {resource.status === 'archived' ? <Badge tone="quiet">Archived</Badge> : null}
                  </div>
                  <p className="mt-0.5 line-clamp-1 text-[11px] text-faint">
                    {RESOURCE_TYPE_LABELS[resource.resource_type] ?? resource.resource_type}
                    {resource.description ? ` · ${resource.description}` : ''}
                  </p>
                  <div className="mt-1.5 flex flex-wrap items-center gap-1.5">
                    {(detail?.topics ?? resource.topic_ids.map((id) => ({ topic_id: id, name: topicMap.get(id)?.name ?? 'Topic' }))).map((topic) => (
                      <span key={topic.topic_id} className="rounded border border-line px-1.5 py-0.5 text-[10px] text-muted">
                        {topic.name}
                      </span>
                    ))}
                  </div>
                </div>
                <div className="flex shrink-0 items-center gap-1">
                  <span className="mr-2 hidden text-[10px] text-faint sm:block">{formatDate(resource.created_at)}</span>
                  {resource.location ? (
                    <a
                      href={resource.location}
                      target="_blank"
                      rel="noreferrer"
                      aria-label={`Open ${resource.title} in a new tab`}
                      title="Open location"
                      className="flex size-8 items-center justify-center rounded-md text-faint transition-colors hover:bg-raised hover:text-paper focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-brass/50"
                    >
                      <ExternalLink className="size-3.5" aria-hidden="true" />
                    </a>
                  ) : null}
                  <Button size="sm" variant="ghost" onClick={() => openEdit(resource)} loading={pendingEdit === resource.resource_id}>
                    Edit
                  </Button>
                  {resource.status === 'archived' ? (
                    <IconButton
                      label={`Restore ${resource.title}`}
                      onClick={() => archive.mutate(resource)}
                      disabled={archive.isPending}
                    >
                      <RotateCcw className="size-3.5" aria-hidden="true" />
                    </IconButton>
                  ) : (
                    <IconButton
                      label={`Archive ${resource.title}`}
                      onClick={() => setArchiveTarget(resource)}
                      disabled={archive.isPending}
                    >
                      <Archive className="size-3.5" aria-hidden="true" />
                    </IconButton>
                  )}
                </div>
              </li>
            )
          })}
        </ul>
      ) : (
        <EmptyState
          icon={<Library className="size-5" />}
          title={query || type || topicFilter ? 'No Resources match these filters' : 'No Resources yet'}
          description="Add the material you already use. A Resource must belong to at least one Topic."
          action={
            <Button variant="primary" onClick={() => setModal({})}>
              <Plus className="size-4" aria-hidden="true" /> Add a Resource
            </Button>
          }
        />
      )}

      <p className="mt-4 flex items-center gap-1.5 text-[11px] text-faint">
        {list.length} {pluralize(list.length, 'resource')} shown
        <span aria-hidden="true">·</span>
        Archived Resources stay in historical Sessions.
      </p>

      {modal ? (
        <ResourceFormModal
          resource={modal.resource}
          topics={topics.data?.data ?? []}
          onClose={() => setModal(null)}
        />
      ) : null}
      <ConfirmDialog
        open={Boolean(archiveTarget)}
        onOpenChange={(open) => {
          if (!open) setArchiveTarget(null)
        }}
        title={`Archive ${archiveTarget?.title ?? 'this Resource'}?`}
        description="The Resource leaves the active library. Sessions that already used it keep their history."
        confirmLabel="Archive resource"
        loading={archive.isPending}
        onConfirm={() => archiveTarget && archive.mutate(archiveTarget)}
      />

      <span className="sr-only">
        Last refresh {relativeTime(new Date().toISOString())}
      </span>
    </div>
  )
}
