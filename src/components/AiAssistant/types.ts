import type { Locale } from "../../i18n/config";

export type AssistantRoleArea = "patient" | "clinical";

export interface AssistantAction {
  type: "navigate" | "switch_language" | "start_guide_tour";
  href?: string;
  home_href?: string;
  locale?: Locale;
  label?: string;
}

export interface AssistantCard {
  title: string;
  subtitle?: string;
  badge?: string | null;
  href?: string;
}

export interface AssistantConfirmation {
  action_type: string;
  title: string;
  description: string;
  confirm_label: string;
  destructive?: boolean;
  params: Record<string, unknown>;
}

export interface AssistantCommandResponse {
  reply: string;
  language: Locale;
  intent: string;
  action?: AssistantAction | null;
  cards?: AssistantCard[];
  confirmation?: AssistantConfirmation | null;
  emergency?: boolean;
}

export interface AssistantExecuteResponse {
  ok: boolean;
  reply: string;
  refresh?: string[];
}

export interface AssistantMessage {
  id: string;
  role: "user" | "assistant";
  text: string;
  actionLabel?: string;
  cards?: AssistantCard[];
  confirmation?: AssistantConfirmation | null;
  confirmationState?: "pending" | "confirmed" | "cancelled";
  emergency?: boolean;
}
