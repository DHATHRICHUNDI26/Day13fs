interface MetricCardProps {
  label: string;
  value: string | number;
  testId: string;
}

export default function MetricCard({ label, value, testId }: MetricCardProps) {
  return (
    <article className="metric-card" aria-label={label} data-testid={testId}>
      <h2>{label}</h2>
      <p className="metric-value">{value}</p>
    </article>
  );
}
