import { Link } from "react-router-dom";

import { formatUtc } from "../api/client";
import type { Ticket } from "../types/api";
import SlaBadge from "./SlaBadge";

interface TicketTableProps {
  tickets: Ticket[];
}

export default function TicketTable({ tickets }: TicketTableProps) {
  return (
    <table className="ticket-table">
      <caption className="visually-hidden">Tickets and their SLA status</caption>
      <thead>
        <tr>
          <th scope="col">Subject</th>
          <th scope="col">Priority</th>
          <th scope="col">Status</th>
          <th scope="col">SLA due (UTC)</th>
          <th scope="col">SLA status</th>
        </tr>
      </thead>
      <tbody>
        {tickets.map((ticket) => (
          <tr key={ticket.id} data-testid={`ticket-row-${ticket.id}`}>
            <td>
              <Link to={`/tickets/${ticket.id}`}>{ticket.subject}</Link>
            </td>
            <td className="capitalize">{ticket.priority ?? "Unknown"}</td>
            <td className="capitalize">{ticket.status.replace("_", " ")}</td>
            <td data-testid={`ticket-due-${ticket.id}`}>{formatUtc(ticket.sla_due_at)}</td>
            <td>
              <SlaBadge
                classification={ticket.sla_classification}
                dueUnavailable={ticket.sla_due_at === null}
              />
            </td>
          </tr>
        ))}
      </tbody>
    </table>
  );
}
