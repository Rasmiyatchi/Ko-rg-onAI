// Shapes returned by the FastAPI backend (backend/app/serializers.py, services/pharmacy.py).

export type Role = 'farmer' | 'agronomist' | 'pharmacy_owner' | 'admin' | 'superadmin';
export const ADMIN_ROLES: Role[] = ['admin', 'superadmin'];

export interface Consent { kind: string; version: string; accepted_at: string }

export interface User {
  id: number;
  email: string | null;
  phone: string | null; // contact for deliveries (not a login)
  name: string | null;
  role: Role;
  region: string | null;
  district: string | null;
  crops: string[];
  farm_type: 'household' | 'farm';
  language: string;
  profile_complete: boolean;
  consents?: Consent[];
  is_active?: boolean;
}

export interface Place { id: string; uz: string; ru: string; lat?: number; lng?: number }

export interface AppConfig {
  env: string;
  pharmacy_enabled: boolean;
  chat_enabled: boolean;
  registration_open: boolean;
  announcement: { uz: string; ru: string };
  engine: string;
  engine_available: boolean;
  gemini_available: boolean;
  model: { version: string; crops: Record<string, string[]> } | null; // what our own model knows
  engine_is_mock: boolean;
  contacts: { telegram: string; phone: string; email: string };
  payment_url: string;
  regions: Place[];
  districts: Place[];
  pilot_region: string;
  limits: { max_images: number; max_image_mb: number; min_image_side: number };
  thresholds: { low: number; high: number };
  dev_mailbox_url: string;
}

export interface Crop {
  id: number;
  slug: string;
  name_uz: string;
  name_ru: string | null;
  name_en: string | null;
  category: string | null;
  image_url: string | null;
  status: string;
  description_uz?: string | null;
  description_ru?: string | null;
  disease_count?: number;
  diseases?: Disease[];
}

export interface Disease {
  id: number;
  slug: string;
  crop_id: number;
  is_healthy: boolean;
  kind: string;
  name_uz: string;
  name_ru: string | null;
  name_en: string | null;
  scientific_name: string | null;
  risk_level: 'low' | 'medium' | 'high';
  status: string;
  crop?: Crop;
  symptoms_uz?: string | null;
  symptoms_ru?: string | null;
  causes_uz?: string | null;
  causes_ru?: string | null;
  season_uz?: string | null;
  season_ru?: string | null;
  similar?: string[];
  similar_diseases?: Disease[];
  treatments?: Treatment[];
  treatment_state?: 'ready' | 'not_prepared' | null;
}

export interface Treatment {
  id: number;
  disease_id: number;
  method: 'agrotechnical' | 'biological' | 'chemical';
  title_uz: string;
  title_ru: string | null;
  description_uz: string | null;
  description_ru: string | null;
  product_name: string | null;
  active_substance: string | null;
  registry_no: string | null;
  dosage: string | null;
  application: string | null;
  precautions: string | null;
  applicable_to: 'household' | 'farm' | 'both';
  status?: string;
  sort_order?: number;
  product_ids?: number[];
}

export interface Prediction { confidence: number; disease: Disease | null; crop: Crop | null }

export type Outcome = 'confident' | 'uncertain' | 'not_detected' | 'not_plant' | 'bad_quality';

export interface Diagnosis {
  id: number;
  crop_hint?: string | null;
  status: 'pending' | 'processing' | 'done' | 'failed';
  outcome: Outcome | null;
  confidence: number | null;
  needs_review: boolean;
  engine: string | null;
  engine_version?: string | null;
  created_at: string;
  district: string | null;
  image_ids: number[];
  disease: Disease | null;
  crop: Crop | null;
  error_code: string | null;
  source?: string;
  predictions?: Prediction[];
  quality_issues?: string[];
  reasoning_short?: string | null;
  latency_ms?: number | null;
  cache_hit?: boolean;
  treatments?: Treatment[];
  treatment_state?: 'ready' | 'not_prepared' | null;
  warning?: { key: string; text_uz: string };
  disease_detail?: Disease;
  engine_details?: Record<string, any>;
  feedback?: { id: number; verdict: string; correct_disease_id: number | null; comment: string | null; created_at: string }[];
  user?: { id: number; name: string | null; district: string | null } | null;
  feedback_count?: number;
}

export interface PharmacyPublic {
  id: number;
  name: string;
  address: string;
  district: string;
  phone: string;
  work_hours: string;
  delivery_mode: 'self' | 'pickup' | 'partner';
  rating_avg: number;
  rating_count: number;
  lat: number | null;
  lng: number | null;
}

export interface PharmacyPrivate extends PharmacyPublic {
  stir: string;
  region: string;
  license_no: string;
  license_valid_until: string;
  status: 'pending' | 'verified' | 'rejected' | 'suspended';
  status_note: string | null;
  commission_rate: number | null;
  documents: { id: number; doc_code: string; filename: string }[];
  zones: { district: string; fee_uzs: number; min_order_uzs: number; eta_hours: number }[];
  owner?: { id: number; email: string | null; phone: string | null; name: string | null } | null;
}

export interface Product {
  id: number;
  name: string;
  active_substance: string | null;
  manufacturer: string | null;
  pack_size: string | null;
  registry_no: string;
  category: string;
  image_url: string | null;
  is_active: boolean;
  min_price_uzs?: number;
  offers_count?: number;
}

export interface Offer {
  pharmacy: PharmacyPublic;
  stock_id: number;
  product_id: number;
  price_uzs: number;
  qty_available: number;
  can_deliver: boolean;
  delivery_fee_uzs: number | null;
  min_order_uzs: number | null;
  eta_hours: number | null;
  distance_km: number | null;
}

export interface OrderEvent { status: string; actor_id: number | null; note: string | null; created_at: string }

export interface Order {
  id: number;
  status: string;
  pharmacy: PharmacyPublic | null;
  fulfillment: 'delivery' | 'pickup';
  payment_method: string;
  subtotal_uzs: number;
  delivery_fee_uzs: number;
  total_uzs: number;
  platform_fee_uzs: number;
  pharmacy_payout_uzs: number;
  commission_rate: number;
  address: string | null;
  district: string;
  phone: string;
  comment: string | null;
  eta_hours: number | null;
  diagnosis_id: number | null;
  accept_deadline: string | null;
  created_at: string;
  items: { product_id: number; name: string; registry_no: string; qty: number; price_uzs: number }[];
  events?: OrderEvent[];
  review?: { rating: number; comment: string | null } | null;
  dispute?: { reason: string; description: string | null; status: string; resolution_note: string | null } | null;
}
