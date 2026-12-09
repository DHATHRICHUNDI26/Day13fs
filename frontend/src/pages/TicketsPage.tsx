import { useCallback, useEffect, useState, type FormEvent } from "react";

import { createTicket, listTickets } from "../api/client";
import TicketTable from "../components/TicketTable";
import type { Priority, Ticket } from "../types/api";

const PRIORITIES: Priority[] = ["critical", "high", "medium", "low"];

function errorMessage(error: unknown): string {
  return error instanceof Error ? error.message : "Unexpected error";
}

export default function TicketsPage() {
  const [tickets, setTickets] = useState<Ticket[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [subject, setSubject] = useState("");
  const [description, setDescription] = useState("");
  const [priority, setPriority] = useState<Priority>("medium");
  const [creating, setCreating] = useState(false);
  const [formError, setFormError] = useState<string | null>(null);

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      setTickets(await listTickets());
    } catch (caught) {
      setError(errorMessage(caught));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void load();
  }, [load]);

  async function onCreate(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setCreating(true);
    setFormError(null);
    try {
      await createTicket({
        subject: subject.trim(),
        description: description.trim() === "" ? null : description,
        priority,
      });
      setSubject("");
      setDescription("");
      setPriority("medium");
      await load();
    } catch (caught) {
      setFormError(errorMessage(caught));
    } finally {
      setCreating(false);
    }
  }

  return (
    <section>
      <div className="page-heading">
        <h2>Tickets</h2>
        <button type="button" onClick={() => void load()} disabled={loading}>
          Refresh tickets
        </button>
      </div>

      <form className="ticket-form" onSubmit={onCreate} aria-label="Create ticket">
        <h3>New ticket</h3>
        <label htmlFor="ticket-subject">Subject</label>
        <input
          id="ticket-subject"
          value={subject}
          onChange={(event) => setSubject(event.target.value)}
          maxLength={200}
          required
        />

        <label htmlFor="ticket-description">Description</label>
        <textarea
          id="ticket-description"
          value={description}
          onChange={(event) => setDescription(event.target.value)}
          maxLength={5000}
        />

        <label htmlFor="ticket-priority">Priority</label>
        <select
          id="ticket-priority"
          value={priority}
          onChange={(event) => setPriority(event.target.value as Priority)}
        >
          {PRIORITIES.map((value) => (
            <option key={value} value={value}>
              {value}
            </option>
          ))}
        </select>

        <button type="submit" disabled={creating}>
          {creating ? "Creating ticket…" : "Create ticket"}
        </button>
        {formError ? (
          <p role="alert" className="error">
            {formError}
          </p>
        ) : null}
      </form>

      {loading ? <p>Loading tickets…</p> : null}
      {error ? (
        <p role="alert" className="error">
          Unable to load tickets. {error}
        </p>
      ) : null}
      {!loading && !error && tickets.length === 0 ? <p>No tickets yet.</p> : null}
      {!loading && !error && tickets.length > 0 ? <TicketTable tickets={tickets} /> : null}
    </section>
  );
}
