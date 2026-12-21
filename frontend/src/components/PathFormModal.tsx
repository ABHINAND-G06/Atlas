// Create and edit a Learning Path.

import { useMutation, useQueryClient } from '@tanstack/react-query'
import { useState } from 'react'
import { toast } from 'sonner'

import { api } from '../lib/api'
import type { LearningPathDetail, Topic } from '../lib/types'
import { errorMessage } from '../lib/utils'
import { TopicMultiSelect } from './TopicSelect'
import { Button, Field, Input, Modal, Select, Textarea } from './ui'

export function PathFormModal({
  path,
  topics,
  onClose,
  onSaved,
}: {
  path?: LearningPathDetail
  topics: Topic[]
  onClose: () => void
  onSaved: (path: LearningPathDetail) => void
}) {
  const queryClient = useQueryClient()
  const editing = Boolean(path)
  const [name, setName] = useState(path?.name ?? '')
  const [description, setDescription] = useState(path?.description ?? '')
  const [status, setStatus] = useState<string>(path?.status ?? 'active')
  const [topicIds, setTopicIds] = useState<string[]>(path?.topics.map((topic) => topic.topic_id) ?? [])
  const [error, setError] = useState('')

  const save = useMutation({
    mutationFn: () =>
      editing
        ? api.paths.update(path!.learning_path_id, {
            name,
            description: description.trim() || null,
            status: status as LearningPathDetail['status'],
          })
        : api.paths.create({
            name,
            description: description.trim() || null,
            topic_ids: topicIds,
          }),
    onSuccess: (saved) => {
      queryClient.invalidateQueries({ queryKey: ['paths'] })
      queryClient.invalidateQueries({ queryKey: ['dashboard'] })
      queryClient.invalidateQueries({ queryKey: ['progress'] })
      toast.success(editing ? 'Learning Path updated.' : 'Learning Path created.')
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
      title={editing ? 'Edit Learning Path' : 'Create a Learning Path'}
      description={
        editing
          ? 'Change the name, description or lifecycle state of this path.'
          : 'A path groups Topics under one longer goal. Start with a clear name.'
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
                setError('Enter a Learning Path name.')
                return
              }
              setError('')
              save.mutate()
            }}
          >
            {editing ? 'Save changes' : 'Create path'}
          </Button>
        </>
      }
    >
      <div className="space-y-4">
        <Field label="Name" htmlFor="path-name">
          <Input
            id="path-name"
            value={name}
            onChange={(event) => setName(event.target.value)}
            placeholder="Applied mathematics"
            autoFocus
            maxLength={160}
          />
        </Field>
        <Field label="Description" htmlFor="path-description" hint="Optional. State the outcome you want.">
          <Textarea
            id="path-description"
            value={description}
            onChange={(event) => setDescription(event.target.value)}
            placeholder="Build the mathematical foundation for machine learning."
            rows={3}
          />
        </Field>
        {editing ? (
          <Field label="Status" htmlFor="path-status">
            <Select id="path-status" value={status} onChange={(event) => setStatus(event.target.value)}>
              <option value="active">Active</option>
              <option value="paused">Paused</option>
              <option value="completed">Completed</option>
              <option value="archived">Archived</option>
            </Select>
          </Field>
        ) : (
          <TopicMultiSelect
            topics={topics}
            value={topicIds}
            onChange={setTopicIds}
            label="Topics in this path"
            hint="Optional now. You can add or remove Topics from the path later."
          />
        )}
        {error ? (
          <p className="rounded-lg border border-rose/30 bg-rose/10 px-3 py-2 text-[12px] leading-5 text-rose" role="alert">
            {error}
          </p>
        ) : null}
      </div>
    </Modal>
  )
}
