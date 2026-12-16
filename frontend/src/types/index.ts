export type UserRole = 'ADMIN' | 'MANAGER' | 'STAFF'

export interface User {
  id: number
  username: string
  email?: string | null
  full_name: string
  role: UserRole
  phone?: string | null
  is_active: boolean
  last_login_at?: string | null
  created_at: string
}

export interface RecognitionResponse {
  recognition_log_id: number
  success: boolean
  status: 'SUCCESS' | 'LOW_CONFIDENCE' | 'NO_PLATE' | 'ERROR'
  raw_plate?: string | null
  normalized_plate?: string | null
  formatted_plate?: string | null
  ocr_mode: string
  confidence: number
  det_confidence: number
  bbox?: number[] | null
  suggested_vehicle_type?: 'MOTORBIKE' | 'CAR' | null
  candidates: Array<{
    raw_plate: string
    normalized_plate: string
    formatted_plate: string
    confidence: number
    det_confidence: number
    ocr_mode: string
    bbox: number[]
    suggested_vehicle_type: string
  }>
  full_image_url?: string | null
  crop_image_url?: string | null
  full_image_path?: string | null
  crop_image_path?: string | null
  processing_ms: number
  message: string
  requires_confirmation: boolean
  has_active_session: boolean
  active_session?: {
    id: number
    session_code: string
    plate_number: string
    vehicle_type: string
    entry_time: string
    spot_id?: number | null
  } | null
}

export interface ParkingSessionItem {
  id: number
  session_code: string
  vehicle_id: number
  plate_number: string
  normalized_plate: string
  vehicle_type: 'MOTORBIKE' | 'CAR'
  spot_id?: number | null
  spot_code?: string | null
  zone_name?: string | null
  entry_time: string
  exit_time?: string | null
  duration_minutes?: number | null
  status: 'ACTIVE' | 'COMPLETED' | 'CANCELLED' | 'ABNORMAL'
  entry_image_path?: string | null
  exit_image_path?: string | null
  entry_plate_crop_path?: string | null
  exit_plate_crop_path?: string | null
  calculated_fee: number
  discount_amount: number
  final_fee: number
  payment_status: 'UNPAID' | 'PAID' | 'WAIVED'
  notes?: string | null
  is_demo?: boolean
}

export interface PricingRule {
  id: number
  name: string
  vehicle_type: 'MOTORBIKE' | 'CAR'
  pricing_mode: 'HOURLY' | 'PER_TURN' | 'DAILY' | 'OVERNIGHT'
  base_price: number
  hourly_price: number
  first_hours_included: number
  overnight_price: number
  daily_price: number
  max_daily_price?: number | null
  rounding_rule: 'CEIL_HOUR' | 'CEIL_30MIN' | 'EXACT_MINUTE'
  grace_period_minutes: number
  is_default: boolean
  is_active: boolean
  description?: string | null
}

export interface CameraItem {
  id: number
  code: string
  name: string
  camera_type: 'WEBCAM' | 'RTSP' | 'SIMULATION'
  gate_role: 'ENTRY' | 'EXIT' | 'BOTH'
  source_uri: string
  lot_id?: number | null
  is_enabled: boolean
  status: 'ONLINE' | 'OFFLINE' | 'ERROR'
  last_recognition_at?: string | null
  notes?: string | null
}

