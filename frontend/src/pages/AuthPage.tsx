// Sign-in, registration and password reset surface.

import { zodResolver } from '@hookform/resolvers/zod'
import { useMutation, useQueryClient } from '@tanstack/react-query'
import { ArrowRight, BookOpen, Check, ShieldCheck, Sparkles, Timer } from 'lucide-react'
import { useState } from 'react'
import { useForm } from 'react-hook-form'
import { useNavigate } from 'react-router-dom'
import { toast } from 'sonner'
import { z } from 'zod'

import { AtlasMark } from '../components/AppShell'
import { Badge, Button, Field, Input, Select } from '../components/ui'
import { api } from '../lib/api'
import type { User } from '../lib/types'
import { errorMessage, localTimezone, timezoneOptions } from '../lib/utils'

const loginSchema = z.object({
  email: z.string().trim().email('Enter a valid email address.'),
  password: z.string().min(1, 'Enter your password.'),
})

const registerSchema = z.object({
  display_name: z.string().trim().min(1, 'Enter your name.').max(120),
  email: z.string().trim().email('Enter a valid email address.'),
  password: z
    .string()
    .min(8, 'Use at least 8 characters.')
    .max(128)
    .regex(/[A-Za-z]/, 'Include at least one letter.')
    .regex(/[0-9]/, 'Include at least one number.'),
  timezone: z.string().min(1, 'Choose a timezone.'),
})

type LoginValues = z.infer<typeof loginSchema>
type RegisterValues = z.infer<typeof registerSchema>
type Mode = 'login' | 'register' | 'reset'

function BrandStory() {
  return (
    <section className="relative flex flex-col justify-between overflow-hidden px-6 py-8 sm:px-10 lg:px-12 lg:py-10">
      <div className="pointer-events-none absolute inset-0 bg-[radial-gradient(ellipse_at_15%_0%,rgba(227,181,102,0.10),transparent_58%)]" />
      <div className="relative">
        <div className="flex items-center gap-2.5 text-brass">
          <AtlasMark className="size-8" />
          <span className="text-[17px] font-semibold tracking-[-0.01em] text-paper">Atlas</span>
        </div>
        <h1 className="mt-14 max-w-xl text-[34px] font-semibold leading-[1.08] tracking-[-0.035em] text-paper sm:text-[46px] lg:mt-20">
          A learning workspace that remembers where you stopped.
        </h1>
        <p className="mt-5 max-w-lg text-[15px] leading-7 text-muted">
          Organize the subjects you study, collect the material that matters, and return to the exact
          thought you left behind.
        </p>
      </div>

      <div className="relative mt-12 max-w-lg lg:mt-16">
        <div className="rounded-2xl border border-line bg-surface/80 p-4 shadow-[0_20px_70px_rgba(0,0,0,0.35)]">
          <div className="flex items-center justify-between gap-3 border-b border-line pb-3">
            <div className="flex items-center gap-2 text-[11px] text-faint">
              <span className="size-1.5 rounded-full bg-mint" />
              Last learned
            </div>
            <span className="text-[10px] uppercase tracking-[0.14em] text-faint">2h ago</span>
          </div>
          <div className="pt-4">
            <div className="flex items-start justify-between gap-6">
              <div>
                <p className="text-[19px] font-semibold tracking-[-0.015em] text-paper">Linear Algebra</p>
                <p className="mt-1 text-[12px] leading-5 text-muted">
                  Worked through eigenvectors and diagonalization.
                </p>
              </div>
              <span className="rounded-md border border-brass/25 bg-brass/10 px-2 py-1 text-[11px] font-medium text-brass-strong">
                62%
              </span>
            </div>
            <div className="mt-4 h-1 overflow-hidden rounded-full bg-white/7">
              <div className="h-full w-[62%] rounded-full bg-brass" />
            </div>
            <div className="mt-3 flex items-center gap-4 text-[11px] text-faint">
              <span className="inline-flex items-center gap-1.5">
                <Timer className="size-3" /> 42 min
              </span>
              <span className="inline-flex items-center gap-1.5">
                <BookOpen className="size-3" /> 3 resources
              </span>
              <span className="inline-flex items-center gap-1.5">
                <Check className="size-3 text-mint" /> 1 task done
              </span>
            </div>
          </div>
        </div>

        <div className="mt-4 grid grid-cols-3 gap-2.5">
          {[
            ['Next', 'Practice 4 proofs'],
            ['Path', 'Applied mathematics'],
            ['Goal', '30 min today'],
          ].map(([label, value]) => (
            <div key={label} className="rounded-xl border border-line bg-canvas/40 px-3 py-2.5">
              <p className="text-[10px] uppercase tracking-[0.14em] text-faint">{label}</p>
              <p className="mt-1.5 text-[12px] font-medium leading-4 text-paper">{value}</p>
            </div>
          ))}
        </div>
      </div>

      <div className="relative mt-10 flex flex-wrap items-center gap-x-5 gap-y-2 text-[11px] text-faint lg:mt-14">
        <span className="inline-flex items-center gap-1.5">
          <ShieldCheck className="size-3.5 text-mint" /> You control saved data
        </span>
        <span className="inline-flex items-center gap-1.5">
          <Sparkles className="size-3.5 text-brass" /> AI stays advisory
        </span>
      </div>
    </section>
  )
}

function LoginForm({ onSwitch }: { onSwitch: (mode: Mode) => void }) {
  const queryClient = useQueryClient()
  const navigate = useNavigate()
  const [formError, setFormError] = useState('')
  const form = useForm<LoginValues>({
    resolver: zodResolver(loginSchema),
    defaultValues: { email: '', password: '' },
  })

  const mutation = useMutation({
    mutationFn: api.auth.login,
    onSuccess: (user) => {
      queryClient.setQueryData(['me'], user)
      toast.success(`Welcome back, ${user.display_name.split(' ')[0]}.`)
      navigate(user.onboarding_completed_at ? '/' : '/onboarding', { replace: true })
    },
    onError: (error) => setFormError(errorMessage(error)),
  })

  return (
    <form
      className="space-y-4"
      onSubmit={form.handleSubmit((values) => {
        setFormError('')
        mutation.mutate(values)
      })}
    >
      <Field label="Email" htmlFor="login-email" error={form.formState.errors.email?.message}>
        <Input
          id="login-email"
          type="email"
          autoComplete="email"
          placeholder="you@example.com"
          {...form.register('email')}
          aria-invalid={Boolean(form.formState.errors.email)}
        />
      </Field>
      <Field label="Password" htmlFor="login-password" error={form.formState.errors.password?.message}>
        <Input
          id="login-password"
          type="password"
          autoComplete="current-password"
          placeholder="Your password"
          {...form.register('password')}
          aria-invalid={Boolean(form.formState.errors.password)}
        />
      </Field>
      {formError ? (
        <p className="rounded-lg border border-rose/30 bg-rose/10 px-3 py-2 text-[12px] leading-5 text-rose" role="alert">
          {formError}
        </p>
      ) : null}
      <Button type="submit" variant="primary" className="w-full" loading={mutation.isPending}>
        Sign in <ArrowRight className="size-4" aria-hidden="true" />
      </Button>
      <div className="flex items-center justify-between text-[12px]">
        <button
          type="button"
          className="text-muted transition-colors hover:text-paper focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-brass/50"
          onClick={() => onSwitch('reset')}
        >
          Forgot password?
        </button>
        <button
          type="button"
          className="font-medium text-brass-strong transition-colors hover:text-brass focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-brass/50"
          onClick={() => onSwitch('register')}
        >
          Create an account
        </button>
      </div>
    </form>
  )
}

function RegisterForm({ onSwitch }: { onSwitch: (mode: Mode) => void }) {
  const queryClient = useQueryClient()
  const navigate = useNavigate()
  const [formError, setFormError] = useState('')
  const form = useForm<RegisterValues>({
    resolver: zodResolver(registerSchema),
    defaultValues: {
      display_name: '',
      email: '',
      password: '',
      timezone: localTimezone(),
    },
  })

  const mutation = useMutation({
    mutationFn: api.auth.register,
    onSuccess: (user: User) => {
      queryClient.setQueryData(['me'], user)
      toast.success('Your workspace is ready.')
      navigate('/onboarding', { replace: true })
    },
    onError: (error) => setFormError(errorMessage(error)),
  })

  return (
    <form
      className="space-y-4"
      onSubmit={form.handleSubmit((values) => {
        setFormError('')
        mutation.mutate(values)
      })}
    >
      <Field label="Your name" htmlFor="register-name" error={form.formState.errors.display_name?.message}>
        <Input
          id="register-name"
          autoComplete="name"
          placeholder="Ada Lovelace"
          {...form.register('display_name')}
          aria-invalid={Boolean(form.formState.errors.display_name)}
        />
      </Field>
      <Field label="Email" htmlFor="register-email" error={form.formState.errors.email?.message}>
        <Input
          id="register-email"
          type="email"
          autoComplete="email"
          placeholder="you@example.com"
          {...form.register('email')}
          aria-invalid={Boolean(form.formState.errors.email)}
        />
      </Field>
      <Field
        label="Password"
        htmlFor="register-password"
        hint="At least 10 characters, with a letter and a number."
        error={form.formState.errors.password?.message}
      >
        <Input
          id="register-password"
          type="password"
          autoComplete="new-password"
          placeholder="Create a password"
          {...form.register('password')}
          aria-invalid={Boolean(form.formState.errors.password)}
        />
      </Field>
      <Field label="Timezone" htmlFor="register-timezone" error={form.formState.errors.timezone?.message}>
        <Select id="register-timezone" {...form.register('timezone')}>
          {timezoneOptions().map((zone) => (
            <option key={zone} value={zone}>
              {zone.replaceAll('_', ' ')}
            </option>
          ))}
        </Select>
      </Field>
      {formError ? (
        <p className="rounded-lg border border-rose/30 bg-rose/10 px-3 py-2 text-[12px] leading-5 text-rose" role="alert">
          {formError}
        </p>
      ) : null}
      <Button type="submit" variant="primary" className="w-full" loading={mutation.isPending}>
        Create my workspace <ArrowRight className="size-4" aria-hidden="true" />
      </Button>
      <p className="text-center text-[12px] text-faint">
        Already have an account?{' '}
        <button
          type="button"
          className="font-medium text-brass-strong hover:text-brass focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-brass/50"
          onClick={() => onSwitch('login')}
        >
          Sign in
        </button>
      </p>
    </form>
  )
}

function ResetForm({ onSwitch }: { onSwitch: (mode: Mode) => void }) {
  const [email, setEmail] = useState('')
  const [token, setToken] = useState('')
  const [debugToken, setDebugToken] = useState('')
  const [newPassword, setNewPassword] = useState('')
  const [stage, setStage] = useState<'request' | 'confirm'>('request')
  const [error, setError] = useState('')

  const request = useMutation({
    mutationFn: api.auth.requestReset,
    onSuccess: (result) => {
      setStage('confirm')
      if (result.debug_reset_token) {
        setDebugToken(result.debug_reset_token)
        setToken(result.debug_reset_token)
      }
      toast.success('Reset request accepted. Check your email.')
    },
    onError: (cause) => setError(errorMessage(cause)),
  })

  const confirm = useMutation({
    mutationFn: () => api.auth.confirmReset(token, newPassword),
    onSuccess: () => {
      toast.success('Password changed. Sign in with the new password.')
      onSwitch('login')
    },
    onError: (cause) => setError(errorMessage(cause)),
  })

  if (stage === 'request') {
    return (
      <form
        className="space-y-4"
        onSubmit={(event) => {
          event.preventDefault()
          setError('')
          request.mutate(email)
        }}
      >
        <p className="text-[13px] leading-6 text-muted">
          Enter the email on your account. The API returns a neutral response for every address.
        </p>
        <Field label="Email" htmlFor="reset-email">
          <Input
            id="reset-email"
            type="email"
            autoComplete="email"
            value={email}
            onChange={(event) => setEmail(event.target.value)}
            placeholder="you@example.com"
            required
          />
        </Field>
        {error ? <p className="text-[12px] leading-5 text-rose">{error}</p> : null}
        <Button type="submit" variant="primary" className="w-full" loading={request.isPending}>
          Request reset
        </Button>
        <button
          type="button"
          className="block w-full text-center text-[12px] text-muted hover:text-paper"
          onClick={() => onSwitch('login')}
        >
          Back to sign in
        </button>
      </form>
    )
  }

  return (
    <form
      className="space-y-4"
      onSubmit={(event) => {
        event.preventDefault()
        setError('')
        confirm.mutate()
      }}
    >
      <div className="rounded-lg border border-brass/25 bg-brass/8 px-3 py-2.5 text-[12px] leading-5 text-brass-strong">
        Request accepted. In local development the API returns the reset token here.
      </div>
      {debugToken ? (
        <Field label="Development reset token" htmlFor="reset-token">
          <Input
            id="reset-token"
            value={token}
            onChange={(event) => setToken(event.target.value)}
            className="font-mono text-[11px]"
          />
        </Field>
      ) : (
        <Field label="Reset token" htmlFor="reset-token">
          <Input
            id="reset-token"
            value={token}
            onChange={(event) => setToken(event.target.value)}
            placeholder="Paste the token from your email"
            required
          />
        </Field>
      )}
      <Field label="New password" htmlFor="reset-password" hint="At least 10 characters, with a letter and a number.">
        <Input
          id="reset-password"
          type="password"
          autoComplete="new-password"
          value={newPassword}
          onChange={(event) => setNewPassword(event.target.value)}
          required
          minLength={10}
        />
      </Field>
      {error ? <p className="text-[12px] leading-5 text-rose">{error}</p> : null}
      <Button type="submit" variant="primary" className="w-full" loading={confirm.isPending}>
        Set new password
      </Button>
      <button
        type="button"
        className="block w-full text-center text-[12px] text-muted hover:text-paper"
        onClick={() => onSwitch('login')}
      >
        Back to sign in
      </button>
    </form>
  )
}

export function AuthPage() {
  const [mode, setMode] = useState<Mode>('login')

  return (
    <div className="min-h-dvh bg-canvas lg:grid lg:grid-cols-[1.06fr_0.94fr]">
      <BrandStory />
      <section className="flex items-center justify-center border-t border-line px-5 py-10 lg:border-l lg:border-t-0 lg:px-10">
        <div className="w-full max-w-[400px]">
          <Badge tone="brass" className="mb-4">
            {mode === 'login' ? 'Welcome back' : mode === 'register' ? 'New workspace' : 'Account recovery'}
          </Badge>
          <h2 className="text-[24px] font-semibold tracking-[-0.025em] text-paper">
            {mode === 'login' ? 'Sign in to Atlas' : mode === 'register' ? 'Create your account' : 'Reset your password'}
          </h2>
          <p className="mb-6 mt-1.5 text-[13px] leading-6 text-muted">
            {mode === 'login'
              ? 'Continue from your last learning context.'
              : mode === 'register'
                ? 'Start with a calm place for the subjects you study.'
                : 'We will help you set a new password.'}
          </p>
          {mode === 'login' ? <LoginForm onSwitch={setMode} /> : null}
          {mode === 'register' ? <RegisterForm onSwitch={setMode} /> : null}
          {mode === 'reset' ? <ResetForm onSwitch={setMode} /> : null}
          <p className="mt-8 border-t border-line pt-4 text-[11px] leading-5 text-faint">
            By continuing, you agree to keep your account credentials private. Atlas stores sessions in
            secure cookies and protects changes with CSRF tokens.
          </p>
        </div>
      </section>
    </div>
  )
}
