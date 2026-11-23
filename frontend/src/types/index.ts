// TypeScript interfaces for AI-Assisted Medical Imaging System
// FOR EDUCATIONAL USE ONLY — NOT FOR CLINICAL DIAGNOSIS OR TREATMENT

export interface User {
  id: string
  email: string
  full_name: string
  role: 'radiologist' | 'admin' | 'viewer'
  is_active: boolean
  created_at: string
}

export interface Study {
  id: string
  orthanc_study_id: string
  patient_id: string
  modality: string
  status: 'pending' | 'processing' | 'reviewed' | 'failed'
  description?: string
  created_at: string
}

export interface StudiesPage {
  items: Study[]
  total: number
  page: number
  size: number
}

export interface PredictionItem {
  label: string
  confidence: number
}

export interface InferenceResult {
  id: string
  study_id: string
  predictions: PredictionItem[]
  heatmap_path?: string
  inference_time_ms: number
  model_version: string
  created_at: string
}

export interface Review {
  id: string
  study_id: string
  reviewer_id: string
  decision: 'approved' | 'rejected' | 'needs_review'
  notes?: string
  created_at: string
}

export interface AuditLog {
  id: string
  user_id?: string
  action: string
  resource_type: string
  resource_id: string
  details?: Record<string, unknown>
  ip_address?: string
  created_at: string
}

export interface Token {
  access_token: string
  token_type: string
}
