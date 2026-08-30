export type DecisionStatus =
  | 'BUY_NOW'
  | 'GOOD_PRICE'
  | 'NEAR_TARGET'
  | 'WAIT'
  | 'ABOVE_BUDGET'
  | 'UNAVAILABLE'
  | 'FETCH_FAILED';

export interface Retailer {
  id: number;
  name: string;
  base_url: string;
  trust_level: 'OFFICIAL' | 'MAJOR_RETAILER' | 'MARKETPLACE' | 'UNKNOWN';
  active: boolean;
  created_at: string;
}

export interface PriceObservation {
  id: number;
  listing_id: number;
  price: number | null;
  mrp: number | null;
  availability: boolean;
  seller: string | null;
  currency: string;
  status: 'SUCCESS' | 'FETCH_FAILED' | 'UNAVAILABLE';
  error_message: string | null;
  checked_at: string;
}

export interface ProductListing {
  id: number;
  product_id: number;
  retailer_id: number;
  url: string;
  variant: string | null;
  seller: string | null;
  active: boolean;
  created_at: string;
  updated_at: string;
  retailer: Retailer;
  latest_observation: PriceObservation | null;
}

export interface ProductDetail {
  id: number;
  name: string;
  brand: string | null;
  model: string | null;
  target_price: number;
  max_price: number;
  currency: string;
  image_url: string | null;
  active: boolean;
  created_at: string;
  updated_at: string;
  listings: ProductListing[];
  current_lowest_price: number | null;
  historical_low: number | null;
  historical_high: number | null;
  average_price: number | null;
  decision_status: DecisionStatus;
  recommendation_reason: string;
}

export interface SchedulerInfo {
  timezone: string;
  check_times: string[];
  next_check: string | null;
  last_check: string | null;
  last_failed_check: string | null;
  checks_today: number;
}

export interface TelegramSettings {
  bot_token: string;
  chat_id: string;
  notifications_enabled: boolean;
}

export interface NotificationEvent {
  id: number;
  product_id: number;
  listing_id: number | null;
  type: 'DAILY_REPORT' | 'PRICE_DROP' | 'TARGET_REACHED' | 'EXCEPTIONAL_DEAL';
  message: string;
  price: number | null;
  sent_at: string;
  success: boolean;
  error_message: string | null;
}

export interface ListingCheckResult {
  retailer: string;
  status: string;
  price: number | null;
  mrp: number | null;
  seller: string | null;
  availability: boolean;
  message: string;
}

export interface CheckNowResponse {
  product_id: number;
  product_name: string;
  timestamp: string;
  results: ListingCheckResult[];
  lowest_price: number | null;
  decision_status: DecisionStatus;
  telegram_alert_sent: boolean;
}
