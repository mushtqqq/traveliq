"use client";

import { useEffect, useState, useCallback, type FormEvent } from "react";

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
  const [settings, setSettings] = useState<{automation_enabled:boolean; notification_email:string} | null>(null);
  const [settingsMessage, setSettingsMessage] = useState("");
  const [savingSettings, setSavingSettings] = useState(false);
  const [retrying, setRetrying] = useState<number | null>(null);
  const [retryMessage, setRetryMessage] = useState("");
  const [savedEnabled, setSavedEnabled] = useState(false);

  useEffect(() => {
    let cancelled = false;
    setSettings(null);
    setSavedEnabled(false);
    fetch(`${API}/agency-settings/automation`, {
      headers: {Authorization: `Bearer ${token}`}, cache: "no-store"
    }).then(async r => {
      if (r.status === 401) window.dispatchEvent(new Event("traveliq-expired"));
      if (!r.ok) throw new Error(r.status === 403 ? "Only administrators can manage automation settings." : "Unable to load automation settings.");
      const data = await r.json();
      if (!cancelled) {
        setSettings({automation_enabled: data.automation_enabled, notification_email: data.notification_email || ""});
        setSavedEnabled(data.automation_enabled);
      }
    }).catch(err => {if (!cancelled) setSettingsMessage(err.message);});
    return () => {cancelled = true;};
  }, [token]);

  async function saveSettings(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    if (!settings || savingSettings) return;
    setSavingSettings(true); setSettingsMessage("");
    try {
      const r = await fetch(`${API}/agency-settings/automation`, {
        method: "PUT", headers: {Authorization: `Bearer ${token}`, "Content-Type": "application/json"},
        body: JSON.stringify({...settings, notification_email: settings.notification_email.trim() || null})
      });
      if (r.status === 401) window.dispatchEvent(new Event("traveliq-expired"));
      const data = await r.json();
      if (!r.ok) throw new Error(typeof data.detail === "string" ? data.detail : "Check your settings and email address.");
      setSettings({automation_enabled: data.automation_enabled, notification_email: data.notification_email || ""});
      setSavedEnabled(data.automation_enabled);
      setSettingsMessage("Automation preferences saved. Delivery also requires server email activation.");
    } catch (err) {setSettingsMessage(err instanceof Error ? err.message : "Save failed.");}
    finally {setSavingSettings(false);}
  }

  async function retryEvent(id: number) {
    if (retrying !== null || !savedEnabled || !window.confirm("Queue this failed event for another delivery attempt?")) return;
    setRetrying(id); setRetryMessage("");
    try {
      const r = await fetch(`${API}/automation/events/${id}/retry`, {method:"POST", headers:{Authorization:`Bearer ${token}`}});
      if (r.status === 401) window.dispatchEvent(new Event("traveliq-expired"));
      const data = await r.json();
      if (!r.ok) throw new Error(typeof data.detail === "string" ? data.detail : "Retry failed.");
      setRetryMessage("Event queued for retry. No email has been sent by this action.");
      await loadData();
    } catch (err) {setRetryMessage(err instanceof Error ? err.message : "Retry failed.");}
    finally {setRetrying(null);}
  }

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

    return new Date(/(?:Z|[+-]\d{2}:\d{2})$/i.test(value) ? value : value + "Z").toLocaleString("en-IN", {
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

      <section className="panel studio-form" style={{marginBottom:20}}>
        <h3>Agency automation settings</h3>
        <p className="muted">Saved preference: {settings ? (savedEnabled ? "Enabled" : "Disabled") : "Unavailable"}. Actual delivery depends on server configuration.</p>
        {settings && <form onSubmit={saveSettings}>
          <fieldset disabled={savingSettings}>
            <label style={{display:"flex",flexDirection:"row",alignItems:"center",gap:10}}>
              <input type="checkbox" style={{width:"auto"}} checked={settings.automation_enabled} onChange={e=>setSettings({...settings,automation_enabled:e.target.checked})}/>
              Enable agency automation
            </label>
            <label>Notification email (optional)
              <input type="email" maxLength={254} value={settings.notification_email} onChange={e=>setSettings({...settings,notification_email:e.target.value})} placeholder="notifications@youragency.com"/>
            </label>
            <p className="muted">New enquiries can queue a customer acknowledgement and, if a notification address is configured, an internal reminder after 24 hours. Use only an address you control.</p>
            <button className="primary-button submit-button" type="submit">{savingSettings ? "Saving..." : "Save automation settings"}</button>
          </fieldset>
        </form>}
        {settingsMessage && <p className="notice" role="status">{settingsMessage}</p>}
      </section>
      {retryMessage && <p className="notice" role="status">{retryMessage}</p>}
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
                  <td>{event.error_message || "-"}
                    {event.status === "Failed" && settings && <div><button className="export-button" disabled={!savedEnabled || retrying !== null || loading || savingSettings} onClick={()=>void retryEvent(event.id)}>{retrying === event.id ? "Queuing..." : "Retry"}</button></div>}
                  </td>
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
