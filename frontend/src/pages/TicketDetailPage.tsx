import { useCallback, useEffect, useState, type FormEvent } from "react";
import { Link, useParams } from "react-router-dom";

import { ApiError, formatUtc, getTicket, updateTicket } from "../api/client";
import SlaBadge from "../components/SlaBadge";
import type { Priority, Status, Ticket } from "../types/api";

const PRIORITIES: Priority[] = ["critical", "high", "medium", "low"];
const STATUSES: Status[] = ["open", "in_progress", "resolved"];

type ViewState = "loading" | "ready" | "not-found" | "error";

function errorMessage(error: unknown): string {
  return error instanceof Error ? error.message : "Unexpected error";
}

export default function TicketDetailPage() {
  const { id } = useParams<{ id: string }>();
  const ticketId = Number(id);

  const [ticket, setTicket] = useState<Ticket | null>(null);
  const [viewState, setViewState] = useState<ViewState>("loading");
  const [loadError, setLoadError] = useState<string | null>(null);
  const [priority, setPriority] = useState<Priority>("medium");
  const [status, setStatus] = useState<Status>("open");
  const [saving, setSaving] = useState(false);
  const [saveError, setSaveError] = useState<string | null>(null);

  const applyTicket = useCallback((next: Ticket) => {
    setTicket(next);
    setPriority(next.priority ?? "medium");
    setStatus(next.status);
    setViewState("ready");
  }, []);

  const load = useCallback(async () => {
    if (!Number.isInteger(ticketId) || ticketId <= 0) {
      setViewState("not-found");
      return;
    }

    setViewState("loading");
    setLoadError(null);
    try {
      applyTicket(await getTicket(ticketId));
    } catch (caught) {
      if (caught instanceof ApiError && caught.status === 404) {
        setViewState("not-found");
      } else {
        setLoadError(errorMessage(caught));
        setViewState("error");
      }
    }
  }, [applyTicket, ticketId]);

  useEffect(() => {
    void load();
  }, [load]);

  async function onSave(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setSaving(true);
    setSaveError(null);
    try {
      applyTicket(await updateTicket(ticketId, { priority, status }));
    } catch (caught) {
      setSaveError(errorMessage(caught));
    } finally {
      setSaving(false);
    }
  }

  if (viewState === "loading") {
    return <p>Loading ticket…</p>;
  }

  if (viewState === "not-found") {
    return (
      <section>
        <h2>Ticket not found</h2>
        <p>The requested ticket does not exist.</p>
        <Link to="/tickets">Back to tickets</Link>
      </section>
    );
  }

  if (viewState === "error" || ticket === null) {
    return (
      <section>
        <p role="alert" className="error">
          Unable to load ticket. {loadError}
        </p>
        <button type="button" onClick={() => void load()}>
          Retry
        </button>
      </section>
    );
  }

  return (
    <section>
      <div className="page-heading">
        <h2>{ticket.subject}</h2>
        <button type="button" onClick={() => void load()}>
          Refresh ticket
        </button>
      </div>

      <p>
        <SlaBadge
          classification={ticket.sla_classification}
          dueUnavailable={ticket.sla_due_at === null}
        />
      </p>

      <dl className="ticket-details">
        <dt>Description</dt>
        <dd>{ticket.description ?? "No description"}</dd>
        <dt>Priority</dt>
        <dd className="capitalize">{ticket.priority ?? "Unknown"}</dd>
        <dt>Status</dt>
        <dd className="capitalize">{ticket.status.replace("_", " ")}</dd>
        <dt>Created (UTC)</dt>
        <dd>{formatUtc(ticket.created_at)}</dd>
        <dt>SLA due (UTC)</dt>
        <dd data-testid="sla-due">{formatUtc(ticket.sla_due_at)}</dd>
        <dt>Resolved (UTC)</dt>
        <dd>{ticket.resolved_at ? formatUtc(ticket.resolved_at) : "Not resolved"}</dd>
        {ticket.data_quality_reason ? (
          <>
            <dt>Data quality</dt>
            <dd data-testid="data-quality-reason">{ticket.data_quality_reason}</dd>
          </>
        ) : null}
      </dl>

      <form className="ticket-form" onSubmit={onSave} aria-label="Edit ticket">
        <h3>Edit ticket</h3>
        <label htmlFor="edit-priority">Priority</label>
        <select
          id="edit-priority"
          value={priority}
          onChange={(event) => setPriority(event.target.value as Priority)}
        >
          {PRIORITIES.map((value) => (
            <option key={value} value={value}>
              {value}
            </option>
          ))}
        </select>

        <label htmlFor="edit-status">Status</label>
        <select
          id="edit-status"
          value={status}
          onChange={(event) => setStatus(event.target.value as Status)}
        >
          {STATUSES.map((value) => (
            <option key={value} value={value}>
              {value.replace("_", " ")}
            </option>
          ))}
        </select>

        <button type="submit" disabled={saving}>
          {saving ? "Saving…" : "Save changes"}
        </button>
        {saveError ? (
          <p role="alert" className="error">
            {saveError}
          </p>
        ) : null}
      </form>

      <p>
        <Link to="/tickets">Back to tickets</Link>
      </p>
    </section>
  );
}
