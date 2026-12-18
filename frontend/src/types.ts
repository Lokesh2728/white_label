export type NavView = "overview" | "leads" | "messages" | "broadcast" | "buttons" | "settings";
export type DateRangePreset = "all" | "7d" | "15d" | "30d" | "custom";
export type DateRange = DateRangePreset;

export interface Lead {
  telegram_id: number;
  chat_id: number;
  username: string | null;
  first_name: string;
  last_name: string | null;
  full_name: string;
  lead_status: string;
  notes: string;
  is_opted_out: boolean;
  start_time: string | null;
  last_active_at: string | null;
  created_at: string | null;
  updated_at: string | null;
}

export interface LeadStats {
  total: number;
  active: number;
  opted_out: number;
}

export interface ChatMessageItem {
  id: number;
  sender: "user" | "admin" | "system";
  text: string;
  time: string;
  event_type: string;
}

export interface CampaignMessage {
  id: number;
  step_number: number;
  title: string;
  message_text: string;
  delay_minutes: number;
  media_type: string;
  media_urls?: string;
  is_enabled: boolean;
  created_at: string;
}

export interface MenuButton {
  id: string;
  text: string;
  action_type: string;
  value: string;
  url?: string;
  row_order: number;
  col_order: number;
  enabled: boolean;
  is_single_use?: boolean;
}

export interface BotAccount {
  id: number;
  bot_name: string;
  bot_username: string;
  bot_token_masked?: string;
  is_active: boolean;
  created_at?: string;
}

export interface GlobalSettings {
  support_telegram_username: string;
  telegram_bot_name: string;
  admin_telegram_chat_id: string;
  [key: string]: string;
}

export interface Toast {
  id: string;
  type: "success" | "error" | "info";
  message: string;
}
