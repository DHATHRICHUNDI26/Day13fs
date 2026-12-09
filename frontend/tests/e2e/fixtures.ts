import type { APIRequestContext } from "@playwright/test";

export const API_BASE_URL = "http://127.0.0.1:8000";

export interface SeedTicket {
  subject: string;
  description?: string | null;
  priority: "critical" | "high" | "medium" | "low";
  status: "open" | "in_progress" | "resolved";
  created_at: string;
  resolved_at?: string | null;
}

export async function resetTickets(request: APIRequestContext): Promise<void> {
  const response = await request.post(`${API_BASE_URL}/api/testing/reset`);
  if (response.status() !== 204) {
    throw new Error(`Reset failed with ${response.status()}: ${await response.text()}`);
  }
}

export async function seedTickets(
  request: APIRequestContext,
  tickets: SeedTicket[],
): Promise<void> {
  const response = await request.post(`${API_BASE_URL}/api/testing/seed`, { data: tickets });
  if (response.status() !== 201) {
    throw new Error(`Seed failed with ${response.status()}: ${await response.text()}`);
  }
}

/** ISO 8601 UTC timestamp relative to now, keeping milliseconds for exact due-date math. */
export function isoHoursFromNow(hours: number): string {
  return new Date(Date.now() + hours * 3_600_000).toISOString();
}

/** Render a timestamp the same way the UI does, with an explicit UTC label. */
export function utcLabel(value: string | number): string {
  return `${new Date(value).toISOString().replace(".000Z", "Z")} UTC`;
}

export function dueLabel(createdAt: string, slaHours: number): string {
  return utcLabel(new Date(createdAt).getTime() + slaHours * 3_600_000);
}
