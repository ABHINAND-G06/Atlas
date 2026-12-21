// Create and edit a Project.

import { useMutation, useQueryClient } from '@tanstack/react-query'
import { useState } from 'react'
import { toast } from 'sonner'

import { api } from '../lib/api'
import type { Project, Topic } from '../lib/types'
import { errorMessage } from '../lib/utils'
import { TopicMultiSelect } from './TopicSelect'
import { Button, Field, Input, Modal, Select, Textarea } from './ui'

export function ProjectFormModal({
  project,
  topics,
  onClose,
  onSaved,
}: {
  project?: Project
  topics: Topic[]
  onClose: () => void
  onSaved: (project: Project) => void
}) {
  const queryClient = useQueryClient()
  const editing = Boolean(project)
  const [name, setName] = useState(project?.name ?? '')
  const [description, setDescription] = useState(project?.description ?? '')
  const [status, setStatus] = useState<string>(project?.status ?? 'planning')
  const [topicIds, setTopicIds] = useState<string[]>(
    project?.topics.map((topic) => topic.topic_id) ?? [],
  )
  const [error, setError] = useState('')

  const save = useMutation({
    mutationFn: () =>
      editing
        ? api.projects.update(project!.project_id, {
            name,
            description: description.trim() || null,
            status,
            topic_ids: topicIds,
          })
        : api.projects.create({
            name,
            description: description.trim() || null,
            status,
            topic_ids: topicIds,
          }),
    onSuccess: (saved) => {
      queryClient.invalidateQueries({ queryKey: ['projects'] })
      queryClient.invalidateQueries({ queryKey: ['topics'] })
      queryClient.invalidateQueries({ queryKey: ['dashboard'] })
      toast.success(editing ? 'Project updated.' : 'Project created.')
      onSaved(saved)
    },
    onError: (cause) => setError(errorMessage(cause)),
  })

  return (
    <Modal
      open
      onOpenChange={(open) => {
        if (!open) onClose()
      }}
      title={editing ? 'Edit Project' : 'Create a Project'}
      description={
        editing
          ? 'Change the Project details, its state or the Topics it uses.'
          : 'A Project is a piece of work that uses several Topics. It does not change Topic progress.'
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
              if (!name.trim()) {
                setError('Enter a Project name.')
                return
              }
              setError('')
              save.mutate()
            }}
          >
            {editing ? 'Save changes' : 'Create project'}
          </Button>
        </>
      }
    >
      <div className="space-y-4">
        <Field label="Name" htmlFor="project-name">
          <Input
            id="project-name"
            value={name}
            onChange={(event) => setName(event.target.value)}
            placeholder="Build a personal finance tracker"
            autoFocus
            maxLength={160}
          />
        </Field>
        <Field label="Description" htmlFor="project-description" hint="Optional. State the result this Project produces.">
          <Textarea
            id="project-description"
            value={description}
            onChange={(event) => setDescription(event.target.value)}
            rows={3}
            placeholder="A small app that imports bank exports and shows monthly spending."
          />
        </Field>
        <Field label="Status" htmlFor="project-status">
          <Select id="project-status" value={status} onChange={(event) => setStatus(event.target.value)}>
            <option value="planning">Planning</option>
            <option value="active">Active</option>
            <option value="completed">Completed</option>
            <option value="archived">Archived</option>
          </Select>
        </Field>
        <TopicMultiSelect
          topics={topics}
          value={topicIds}
          onChange={setTopicIds}
          label="Topics this Project uses"
          hint="Optional. A Project can use several Topics or none yet."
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
