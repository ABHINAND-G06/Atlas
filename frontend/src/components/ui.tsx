// Reusable interface primitives.
//
// All controls share one radius, focus ring, border and motion grammar so a
// learner can move between screens without relearning the interface.

import * as DialogPrimitive from '@radix-ui/react-dialog'
import { Check, ChevronDown, LoaderCircle, X } from 'lucide-react'
import {
  type ButtonHTMLAttributes,
  type InputHTMLAttributes,
  type ReactNode,
  type SelectHTMLAttributes,
  type TextareaHTMLAttributes,
} from 'react'
import { Link, type LinkProps } from 'react-router-dom'

import { cn, percent } from '../lib/utils'

type ButtonVariant = 'primary' | 'secondary' | 'ghost' | 'danger'
type ButtonSize = 'sm' | 'md'

const BUTTON_VARIANTS: Record<ButtonVariant, string> = {
  primary:
    'bg-brass text-brass-ink border-transparent hover:bg-brass-strong active:translate-y-px shadow-[0_1px_0_rgba(255,255,255,0.18)_inset]',
  secondary:
    'bg-raised text-paper border-line hover:border-line-strong hover:bg-raised-2 active:translate-y-px',
  ghost:
    'bg-transparent text-muted border-transparent hover:bg-raised hover:text-paper active:translate-y-px',
  danger:
    'bg-transparent text-rose border-rose/35 hover:bg-rose/10 hover:border-rose/55 active:translate-y-px',
}

const BUTTON_SIZES: Record<ButtonSize, string> = {
  sm: 'h-8 px-3 text-[13px] gap-1.5 rounded-lg',
  md: 'h-10 px-4 text-sm gap-2 rounded-[9px]',
}

function buttonClass(variant: ButtonVariant, size: ButtonSize, className?: string) {
  return cn(
    'inline-flex select-none items-center justify-center border font-medium transition-[background-color,border-color,color,transform,box-shadow] duration-150',
    'focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-brass/55 focus-visible:ring-offset-2 focus-visible:ring-offset-canvas',
    'disabled:pointer-events-none disabled:opacity-45',
    BUTTON_VARIANTS[variant],
    BUTTON_SIZES[size],
    className,
  )
}

interface ButtonProps extends ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: ButtonVariant
  size?: ButtonSize
  loading?: boolean
}

export function Button({
  className,
  variant = 'secondary',
  size = 'md',
  loading = false,
  disabled,
  children,
  ...props
}: ButtonProps) {
  return (
    <button
      type="button"
      className={buttonClass(variant, size, className)}
      disabled={disabled || loading}
      {...props}
    >
      {loading ? <LoaderCircle className="size-4 animate-spin" aria-hidden="true" /> : null}
      {children}
    </button>
  )
}

interface ButtonLinkProps extends LinkProps {
  variant?: ButtonVariant
  size?: ButtonSize
}

export function ButtonLink({
  className,
  variant = 'secondary',
  size = 'md',
  children,
  ...props
}: ButtonLinkProps) {
  return (
    <Link className={buttonClass(variant, size, className)} {...props}>
      {children}
    </Link>
  )
}

interface IconButtonProps extends ButtonHTMLAttributes<HTMLButtonElement> {
  label: string
  variant?: ButtonVariant
}

export function IconButton({ className, label, variant = 'ghost', children, ...props }: IconButtonProps) {
  return (
    <button
      type="button"
      aria-label={label}
      title={label}
      className={cn(
        'inline-flex size-9 items-center justify-center rounded-lg border transition-colors duration-150',
        'focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-brass/55 focus-visible:ring-offset-2 focus-visible:ring-offset-canvas',
        'disabled:pointer-events-none disabled:opacity-45',
        BUTTON_VARIANTS[variant],
        className,
      )}
      {...props}
    >
      {children}
    </button>
  )
}

const FIELD_BASE =
  'w-full rounded-[9px] border border-line bg-canvas/60 px-3 text-sm text-paper placeholder:text-faint transition-colors duration-150 hover:border-line-strong focus:border-brass/60 focus:outline-none focus:ring-2 focus:ring-brass/20 disabled:opacity-50'

export function Input({ className, ...props }: InputHTMLAttributes<HTMLInputElement>) {
  return <input className={cn(FIELD_BASE, 'h-10', className)} {...props} />
}

export function Textarea({ className, ...props }: TextareaHTMLAttributes<HTMLTextAreaElement>) {
  return <textarea className={cn(FIELD_BASE, 'min-h-24 py-2.5 leading-6', className)} {...props} />
}

export function Select({ className, children, ...props }: SelectHTMLAttributes<HTMLSelectElement>) {
  return (
    <span className="relative block">
      <select
        className={cn(FIELD_BASE, 'h-10 appearance-none pr-9', className)}
        {...props}
      >
        {children}
      </select>
      <ChevronDown
        className="pointer-events-none absolute right-3 top-1/2 size-4 -translate-y-1/2 text-faint"
        aria-hidden="true"
      />
    </span>
  )
}

interface FieldProps {
  label: string
  htmlFor?: string
  hint?: string
  error?: string
  children: ReactNode
  className?: string
}

export function Field({ label, htmlFor, hint, error, children, className }: FieldProps) {
  return (
    <div className={cn('space-y-1.5', className)}>
      <label htmlFor={htmlFor} className="block text-[13px] font-medium text-paper">
        {label}
      </label>
      {children}
      {error ? (
        <p className="text-xs text-rose" role="alert">
          {error}
        </p>
      ) : hint ? (
        <p className="text-xs leading-5 text-faint">{hint}</p>
      ) : null}
    </div>
  )
}

type BadgeTone = 'neutral' | 'brass' | 'mint' | 'rose' | 'sky' | 'quiet'

const BADGE_TONES: Record<BadgeTone, string> = {
  neutral: 'border-line bg-raised text-muted',
  brass: 'border-brass/25 bg-brass/10 text-brass-strong',
  mint: 'border-mint/25 bg-mint/10 text-mint',
  rose: 'border-rose/30 bg-rose/10 text-rose',
  sky: 'border-sky/25 bg-sky/10 text-sky',
  quiet: 'border-transparent bg-transparent text-faint',
}

export function Badge({
  children,
  tone = 'neutral',
  className,
}: {
  children: ReactNode
  tone?: BadgeTone
  className?: string
}) {
  return (
    <span
      className={cn(
        'inline-flex items-center gap-1 rounded-md border px-1.5 py-0.5 text-[11px] font-medium leading-5 whitespace-nowrap',
        BADGE_TONES[tone],
        className,
      )}
    >
      {children}
    </span>
  )
}

export function StatusDot({ tone = 'neutral' }: { tone?: BadgeTone }) {
  const colors: Record<BadgeTone, string> = {
    neutral: 'bg-faint',
    brass: 'bg-brass',
    mint: 'bg-mint',
    rose: 'bg-rose',
    sky: 'bg-sky',
    quiet: 'bg-faint',
  }
  return <span className={cn('size-1.5 rounded-full', colors[tone])} aria-hidden="true" />
}

export function ProgressBar({
  value,
  label,
  className,
  tone = 'brass',
}: {
  value: number | null | undefined
  label?: string
  className?: string
  tone?: 'brass' | 'mint'
}) {
  const safe = percent(value)
  return (
    <div
      role="progressbar"
      aria-valuemin={0}
      aria-valuemax={100}
      aria-valuenow={safe}
      aria-label={label}
      className={cn('h-1.5 w-full overflow-hidden rounded-full bg-white/7', className)}
    >
      <div
        className={cn(
          'h-full rounded-full transition-[width] duration-500 ease-out',
          tone === 'brass' ? 'bg-brass' : 'bg-mint',
        )}
        style={{ width: `${safe}%` }}
      />
    </div>
  )
}

export function Spinner({ className }: { className?: string }) {
  return (
    <LoaderCircle
      className={cn('size-5 animate-spin text-brass', className)}
      aria-label="Loading"
    />
  )
}

export function Skeleton({ className }: { className?: string }) {
  return <div className={cn('animate-pulse rounded-lg bg-white/5', className)} aria-hidden="true" />
}

export function EmptyState({
  icon,
  title,
  description,
  action,
  className,
}: {
  icon?: ReactNode
  title: string
  description: string
  action?: ReactNode
  className?: string
}) {
  return (
    <div
      className={cn(
        'flex flex-col items-start gap-3 rounded-xl border border-dashed border-line-strong/80 bg-canvas/30 px-5 py-6',
        className,
      )}
    >
      {icon ? <div className="text-brass/80">{icon}</div> : null}
      <div className="space-y-1">
        <p className="text-sm font-medium text-paper">{title}</p>
        <p className="max-w-sm text-sm leading-6 text-muted">{description}</p>
      </div>
      {action}
    </div>
  )
}

export function Segmented<T extends string>({
  value,
  options,
  onChange,
  label,
}: {
  value: T
  options: Array<{ value: T; label: string; count?: number }>
  onChange: (value: T) => void
  label: string
}) {
  return (
    <div
      role="tablist"
      aria-label={label}
      className="inline-flex flex-wrap items-center gap-0.5 rounded-[10px] border border-line bg-canvas/55 p-0.5"
    >
      {options.map((option) => {
        const active = option.value === value
        return (
          <button
            key={option.value}
            type="button"
            role="tab"
            aria-selected={active}
            onClick={() => onChange(option.value)}
            className={cn(
              'inline-flex h-8 items-center gap-1.5 rounded-[8px] px-2.5 text-[13px] font-medium transition-colors duration-150',
              'focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-brass/50',
              active
                ? 'bg-raised-2 text-paper shadow-[0_1px_0_rgba(255,255,255,0.06)_inset]'
                : 'text-faint hover:text-paper',
            )}
          >
            {option.label}
            {option.count !== undefined ? (
              <span className={cn('text-[11px] tabular-nums', active ? 'text-brass' : 'text-faint')}>
                {option.count}
              </span>
            ) : null}
          </button>
        )
      })}
    </div>
  )
}

interface ModalProps {
  open: boolean
  onOpenChange: (open: boolean) => void
  title: string
  description?: string
  children: ReactNode
  footer?: ReactNode
  size?: 'sm' | 'md' | 'lg'
}

const MODAL_WIDTHS = { sm: 'max-w-md', md: 'max-w-xl', lg: 'max-w-2xl' }

export function Modal({
  open,
  onOpenChange,
  title,
  description,
  children,
  footer,
  size = 'md',
}: ModalProps) {
  return (
    <DialogPrimitive.Root open={open} onOpenChange={onOpenChange}>
      <DialogPrimitive.Portal>
        <DialogPrimitive.Overlay className="fixed inset-0 z-40 bg-black/70 backdrop-blur-[2px] data-[state=open]:animate-[fade-in_150ms_ease-out]" />
        <DialogPrimitive.Content
          className={cn(
            'fixed left-1/2 top-1/2 z-50 w-[calc(100vw-2rem)] -translate-x-1/2 -translate-y-1/2 rounded-2xl border border-line bg-surface p-0 shadow-[0_24px_80px_rgba(0,0,0,0.65)]',
            'max-h-[calc(100vh-3rem)] overflow-y-auto data-[state=open]:animate-[modal-in_180ms_cubic-bezier(0.16,1,0.3,1)]',
            MODAL_WIDTHS[size],
          )}
        >
          <div className="flex items-start justify-between gap-4 border-b border-line px-5 py-4">
            <div className="space-y-1">
              <DialogPrimitive.Title className="text-[15px] font-semibold text-paper">
                {title}
              </DialogPrimitive.Title>
              {description ? (
                <DialogPrimitive.Description className="text-[13px] leading-5 text-muted">
                  {description}
                </DialogPrimitive.Description>
              ) : null}
            </div>
            <DialogPrimitive.Close asChild>
              <button
                type="button"
                aria-label="Close dialog"
                className="inline-flex size-8 shrink-0 items-center justify-center rounded-lg text-faint transition-colors hover:bg-raised hover:text-paper focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-brass/50"
              >
                <X className="size-4" aria-hidden="true" />
              </button>
            </DialogPrimitive.Close>
          </div>
          <div className="px-5 py-5">{children}</div>
          {footer ? (
            <div className="flex flex-wrap items-center justify-end gap-2 border-t border-line px-5 py-3.5">
              {footer}
            </div>
          ) : null}
        </DialogPrimitive.Content>
      </DialogPrimitive.Portal>
    </DialogPrimitive.Root>
  )
}

export function ConfirmDialog({
  open,
  onOpenChange,
  title,
  description,
  confirmLabel = 'Delete',
  onConfirm,
  loading = false,
}: {
  open: boolean
  onOpenChange: (open: boolean) => void
  title: string
  description: string
  confirmLabel?: string
  onConfirm: () => void
  loading?: boolean
}) {
  return (
    <Modal
      open={open}
      onOpenChange={onOpenChange}
      title={title}
      description={description}
      size="sm"
      footer={
        <>
          <Button onClick={() => onOpenChange(false)} disabled={loading}>
            Cancel
          </Button>
          <Button variant="danger" onClick={onConfirm} loading={loading}>
            {confirmLabel}
          </Button>
        </>
      }
    >
      <p className="text-sm leading-6 text-muted">
        This action changes saved learning data. You can confirm it now or close this dialog.
      </p>
    </Modal>
  )
}

export function InlineCheck({ checked }: { checked: boolean }) {
  return (
    <span
      className={cn(
        'inline-flex size-4.5 shrink-0 items-center justify-center rounded-[5px] border',
        checked ? 'border-mint/50 bg-mint/15 text-mint' : 'border-line-strong text-transparent',
      )}
      aria-hidden="true"
    >
      <Check className="size-3" strokeWidth={3} />
    </span>
  )
}
