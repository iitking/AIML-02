import client from './client'
import type {
  Token,
  User,
  Study,
  StudiesPage,
  InferenceResult,
  Review,
  AuditLog,
} from '@/types'

// ── Authentication ───────────────────────────────────────────────────────────

export async function login(email: string, password: string): Promise<Token> {
  const { data } = await client.post<Token>('/auth/login', { email, password })
  return data
}

export async function getMe(): Promise<User> {
  const { data } = await client.get<User>('/auth/me')
  return data
}

// ── Studies ──────────────────────────────────────────────────────────────────

export async function getStudies(params: {
  page: number
  size: number
  status?: string
}): Promise<StudiesPage> {
  const { data } = await client.get<StudiesPage>('/studies', { params })
  return data
}

export async function getStudy(id: string): Promise<Study> {
  const { data } = await client.get<Study>(`/studies/${id}`)
  return data
}

export async function uploadDicom(
  file: File,
  onProgress: (pct: number) => void,
): Promise<Study> {
  const formData = new FormData()
  formData.append('file', file)
  const { data } = await client.post<Study>('/studies/upload', formData, {
    headers: { 'Content-Type': 'multipart/form-data' },
    onUploadProgress: (progressEvent) => {
      if (progressEvent.total) {
        onProgress(Math.round((progressEvent.loaded * 100) / progressEvent.total))
      }
    },
  })
  return data
}

// ── Inference ─────────────────────────────────────────────────────────────────

export async function triggerInference(
  studyId: string,
): Promise<{ task_id: string }> {
  const { data } = await client.post<{ task_id: string }>(
    `/inference/${studyId}/run`,
  )
  return data
}

export async function getInferenceResult(
  studyId: string,
): Promise<InferenceResult> {
  const { data } = await client.get<InferenceResult>(
    `/inference/${studyId}/result`,
  )
  return data
}

// ── Reviews ───────────────────────────────────────────────────────────────────

export async function createReview(
  studyId: string,
  body: { decision: string; notes?: string },
): Promise<Review> {
  const { data } = await client.post<Review>('/reviews', {
    study_id: studyId,
    ...body,
  })
  return data
}

export async function getReview(studyId: string): Promise<Review> {
  const { data } = await client.get<Review>(`/reviews/${studyId}`)
  return data
}

export async function updateReview(
  reviewId: string,
  body: Partial<Review>,
): Promise<Review> {
  const { data } = await client.put<Review>(`/reviews/${reviewId}`, body)
  return data
}

// ── Audit Logs ────────────────────────────────────────────────────────────────

export async function getAuditLogs(params: {
  page: number
  size: number
  start_date?: string
  end_date?: string
}): Promise<{ items: AuditLog[]; total: number }> {
  const { data } = await client.get<{ items: AuditLog[]; total: number }>(
    '/audit-logs',
    { params },
  )
  return data
}

// ── Users ─────────────────────────────────────────────────────────────────────

export async function getUsers(): Promise<User[]> {
  const { data } = await client.get<User[]>('/users')
  return data
}
