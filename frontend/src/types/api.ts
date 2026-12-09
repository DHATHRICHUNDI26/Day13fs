export type Priority = "critical" | "high" | "medium" | "low";
export type Status = "open" | "in_progress" | "resolved";
export type SlaClassification =
  | "within_sla"
  | "overdue"
  | "resolved_on_time"
  | "resolved_late"
  | "data_quality_exception";
export type DataQualityReason =
  | "missing_or_invalid_priority"
  | "missing_resolution_timestamp";

export interface Ticket {
  id: number;
  subject: string;
  description: string | null;
  priority: Priority | null;
  status: Status;
  created_at: string;
  resolved_at: string | null;
  updated_at: string;
  sla_due_at: string | null;
  sla_classification: SlaClassification;
  data_quality_reason: DataQualityReason | null;
  is_overdue: boolean;
  is_resolved_late: boolean;
}

export interface TicketCreateInput {
  subject: string;
  description?: string | null;
  priority: Priority;
}

export interface TicketUpdateInput {
  subject?: string;
  description?: string | null;
  priority?: Priority;
  status?: Status;
}

export interface DashboardSummary {
  total_tickets: number;
  within_sla: number;
  overdue: number;
  resolved_late: number;
  data_quality_exceptions: number;
  compliance_percentage: number | null;
  generated_at: string;
}
