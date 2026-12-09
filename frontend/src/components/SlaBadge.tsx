import type { SlaClassification } from "../types/api";

const LABELS: Record<SlaClassification, string> = {
  within_sla: "Within SLA",
  overdue: "Overdue",
  resolved_on_time: "Resolved on time",
  resolved_late: "Resolved late",
  data_quality_exception: "Data quality",
};

interface SlaBadgeProps {
  classification: SlaClassification;
  dueUnavailable?: boolean;
}

export default function SlaBadge({ classification, dueUnavailable = false }: SlaBadgeProps) {
  const label = dueUnavailable ? "SLA unavailable" : LABELS[classification];

  return (
    <span
      className={`sla-badge sla-badge--${classification}${dueUnavailable ? " sla-badge--unavailable" : ""}`}
      aria-label={`SLA status: ${label}`}
      data-classification={classification}
    >
      {label}
    </span>
  );
}
