
"use client";

import { useEffect, useState, useCallback } from "react";

const API =
  process.env.NEXT_PUBLIC_API_URL ||
  "http://localhost:8000";

type Summary = {
  total: number;
  sent: number;
  pending: number;
  failed: number;
  skipped: number;
};

type AutomationEvent = {
  id: number;
  enquiry_id: number;
  customer_name: string;
  destination: string;
  event_type: string;
  recipient: string;
  subject: string;
  status: string;
  attempts: number;
  error_message: string;
  scheduled_at: string;
  created_at: string;
  sent_at: string | null;
};

export default function AutomationStudio({
  token,
}: {
  token: string;
}) {
  const [summary, setSummary] = useState<Summary>({
    total: 0,
    sent: 0,
    pending: 0,
    failed: 0,
    skipped: 0,
  });

  const [events, setEvents] = useState<AutomationEvent[]>([]);
  const [status, setStatus] = useState("All");
  const [eventType, setEventType] = useState("All");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [offset, setOffset] = useState(0);
  const [total, setTotal] = useState(0);

  const limit = 20;

  const loadData = useCallback(async () => {
    setLoading(true);
    setError("");

    try {
      const headers = {
        Authorization: `Bearer ${token}`,
      };

      const params = new URLSearchParams({
        status,
        event_type: eventType,
        limit: String(limit),
        offset: String(offset),
      });

      const [summaryResponse, eventsResponse] =
        await Promise.all([
          fetch(`${API}/automation/summary`, {
            headers,
            cache: "no-store",
          }),
          fetch(`${API}/automation/events?${params}`, {
            headers,
            cache: "no-store",
          }),
        ]);

      if (!summaryResponse.ok || !eventsResponse.ok) {
        throw new Error("Unable to load automation activity.");
      }

      const summaryData = await summaryResponse.json();
      const eventsData = await eventsResponse.json();

      setSummary(summaryData);
      setEvents(eventsData.events);
      setTotal(eventsData.total);
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "Something went wrong."
      );
    } finally {
      setLoading(false);
    }
  }, [token, status, eventType, offset]);

  useEffect(() => {
    loadData();
  }, [loadData]);

  const formatDate = (value: string | null) => {
    if (!value) return "-";

    return new Date(value).toLocaleString("en-IN", {
      dateStyle: "medium",
      timeStyle: "short",
    });
  };

  const cards = [
    { label: "Total Events", value: summary.total, color: "#0f172a" },
    { label: "Emails Sent", value: summary.sent, color: "#16a34a" },
    { label: "Pending", value: summary.pending, color: "#d97706" },
    { label: "Failed", value: summary.failed, color: "#dc2626" },
    { label: "Skipped", value: summary.skipped, color: "#64748b" },
  ];

  return (
    <div className="automation-studio">
      <div className="automation-heading">
        <div>
          <h1>Automation Centre</h1>
          <p>
            Monitor automated emails, follow-ups and
            workflow activity.
          </p>
        </div>

        <button onClick={loadData} disabled={loading}>
          {loading ? "Refreshing..." : "Refresh Activity"}
        </button>
      </div>

      {error && (
        <div className="automation-error">{error}</div>
      )}

      <div className="automation-metrics">
        {cards.map((card) => (
          <div className="automation-metric" key={card.label}>
            <p>{card.label}</p>
            <h2 style={{ color: card.color }}>
              {card.value}
            </h2>
          </div>
        ))}
      </div>

      <div className="automation-performance">
        <h3>Automation Overview</h3>

        <div className="automation-progress">
          {cards.slice(1).map((card) => (
            <div
              key={card.label}
              title={`${card.label}: ${card.value}`}
              style={{
                backgroundColor: card.color,
                width: `${
                  summary.total
                    ? (card.value / summary.total) * 100
                    : 0
                }%`,
              }}
            />
          ))}
        </div>

        <div className="automation-legend">
          {cards.slice(1).map((card) => (
            <span key={card.label}>
              <i style={{ background: card.color }} />
              {card.label}: {card.value}
            </span>
          ))}
        </div>
      </div>

      <div className="automation-table-card">
        <div className="automation-table-header">
          <h3>Automation Activity</h3>

          <div className="automation-filters">
            <select
              value={status}
              onChange={(e) => {
                setStatus(e.target.value);
                setOffset(0);
              }}
            >
              <option value="All">All Statuses</option>
              <option>Sent</option>
              <option>Pending</option>
              <option>Failed</option>
              <option>Skipped</option>
            </select>

            <select
              value={eventType}
              onChange={(e) => {
                setEventType(e.target.value);
                setOffset(0);
              }}
            >
              <option value="All">All Workflows</option>
              <option>Acknowledgement</option>
              <option>Follow-up</option>
            </select>
          </div>
        </div>

        <div className="automation-table-scroll">
          <table className="automation-table">
            <thead>
              <tr>
                <th>Reference</th>
                <th>Customer</th>
                <th>Workflow</th>
                <th>Recipient</th>
                <th>Status</th>
                <th>Scheduled</th>
                <th>Attempts</th>
                <th>Sent At</th>
                <th>Details</th>
              </tr>
            </thead>

            <tbody>
              {events.map((event) => (
                <tr key={event.id}>
                  <td>TIQ-{event.enquiry_id}</td>

                  <td>
                    <strong>{event.customer_name}</strong>
                    <small>{event.destination}</small>
                  </td>

                  <td>{event.event_type}</td>
                  <td>{event.recipient}</td>

                  <td>
                    <span
                      className={`automation-status ${event.status.toLowerCase()}`}
                    >
                      {event.status}
                    </span>
                  </td>

                  <td>{formatDate(event.scheduled_at)}</td>
                  <td>{event.attempts}</td>
                  <td>{formatDate(event.sent_at)}</td>
                  <td>{event.error_message || "-"}</td>
                </tr>
              ))}

              {!loading && events.length === 0 && (
                <tr>
                  <td colSpan={9}>
                    No automation events found.
                  </td>
                </tr>
              )}

              {loading && (
                <tr>
                  <td colSpan={9}>Loading activity...</td>
                </tr>
              )}
            </tbody>
          </table>
        </div>

        <div className="automation-pagination">
          <span>
            Showing {total ? offset + 1 : 0}-
            {Math.min(offset + limit, total)} of {total}
          </span>

          <div>
            <button
              disabled={offset === 0 || loading}
              onClick={() =>
                setOffset(Math.max(0, offset - limit))
              }
            >
              Previous
            </button>

            <button
              disabled={offset + limit >= total || loading}
              onClick={() => setOffset(offset + limit)}
            >
              Next
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}
