"use client";

import { useState, useRef, useEffect, FormEvent, type CSSProperties } from "react";
import {
  Turnstile,
  type TurnstileInstance,
} from "@marsidev/react-turnstile";

import { useParams } from "next/navigation";
import "../enquiry.css";

const API =
  process.env.NEXT_PUBLIC_API_URL ||
  "http://localhost:8000";

const SITE_KEY =
  process.env.NEXT_PUBLIC_TURNSTILE_SITE_KEY || "";

const initialForm = {
  name: "",
  email: "",
  phone: "",
  destination: "",
  travellers: 2,
  budget: 50000,
  travel_date: "",
  consent: false,
};

type PublicAgency = { agency_name: string; agency_slug: string; tagline: string; logo_url: string; brand_color: string; website: string };

export default function EnquiryPage() {
  const { agencySlug } = useParams<{ agencySlug: string }>();
  return <AgencyEnquiry key={agencySlug} agencySlug={agencySlug} />;
}

function AgencyEnquiry({ agencySlug }: { agencySlug: string }) {
  const [agency, setAgency] = useState<PublicAgency | null>(null);
  const [profileError, setProfileError] = useState("");
  const [logoFailed, setLogoFailed] = useState(false);
  useEffect(() => {
    const controller = new AbortController();
    async function load() {
      try {
        const response = await fetch(`${API}/public/agencies/${encodeURIComponent(agencySlug)}`, { cache: "no-store", signal: controller.signal });
        if (!response.ok) throw new Error(response.status === 404 ? "Travel agency not found." : "This enquiry portal is temporarily unavailable.");
        const data = await response.json();
        if (data.agency_slug !== agencySlug || typeof data.agency_name !== "string") throw new Error("Invalid agency profile.");
        if (!controller.signal.aborted) setAgency(data);
      } catch (err) {
        if (!controller.signal.aborted) setProfileError(err instanceof Error ? err.message : "Unable to load agency.");
      }
    }
    void load();
    return () => controller.abort();
  }, [agencySlug]);
  const [form, setForm] = useState(initialForm);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [reference, setReference] = useState("");
  const [captchaToken, setCaptchaToken] = useState("");

  const turnstileRef = useRef<TurnstileInstance>(null);

  async function submitEnquiry(
    e: FormEvent<HTMLFormElement>
  ) {
    e.preventDefault();

    if (loading || !agency) return;

    if (!captchaToken) {
      setError("Please complete the security verification.");
      return;
    }

    setLoading(true);
    setError("");

    try {
      const response = await fetch(
        `${API}/public/enquiries/${encodeURIComponent(agencySlug)}`,
        {
          method: "POST",
          headers: {
            "Content-Type": "application/json",
          },
          body: JSON.stringify({
            ...form,
            travel_date: form.travel_date || null,
            captcha_token: captchaToken,
          }),
        }
      );

      const data = await response.json();

      if (!response.ok) {
        throw new Error(
          typeof data.detail === "string"
            ? data.detail
            : "Please check your details and try again."
        );
      }

      if (typeof data.reference !== "string" || !data.reference) throw new Error("Invalid enquiry response.");
      setReference(data.reference);
      setForm(initialForm);

    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "Unable to submit enquiry."
      );

    } finally {
      setCaptchaToken("");
      turnstileRef.current?.reset();
      setLoading(false);
    }
  }

  if (!agency) return <main className="enquiry-page"><div className="enquiry-state" role="status"><h2>{profileError || "Loading your travel agency..."}</h2>{profileError && <button className="enquiry-submit" onClick={() => window.location.reload()}>Try again</button>}</div></main>;
  const brand = /^#[0-9a-f]{6}$/i.test(agency.brand_color) ? agency.brand_color : "#0d9488";
  const rgb = [1, 3, 5].map(i => parseInt(brand.slice(i, i+2), 16) / 255).map(v => v <= .04045 ? v / 12.92 : ((v+.055)/1.055)**2.4);
  const luminance = .2126*rgb[0]+.7152*rgb[1]+.0722*rgb[2];
  return (
    <main className="enquiry-page" style={{"--agency-brand":brand,"--agency-ink":luminance > .179 ? "#000000" : "#ffffff"} as CSSProperties}>

      <nav className="enquiry-nav">
        <div className="enquiry-logo">
          {!logoFailed && /^https:\/\//i.test(agency.logo_url || "") && <img src={agency.logo_url} alt="" referrerPolicy="no-referrer" onError={() => setLogoFailed(true)} />}
          {agency.agency_name}
        </div>
        <span>{agency.tagline}</span>
      </nav>

      <section className="enquiry-layout">

        <div className="enquiry-intro">

          <div className="enquiry-tag">
            YOUR JOURNEY BEGINS HERE
          </div>

          <h1>
            Dream it.
            <br />
            Plan it.
            <br />
            <span>Experience it.</span>
          </h1>

          <p>
            From peaceful mountain escapes to unforgettable
            international adventures, tell us where you
            want to go and let {agency.agency_name} help you
            plan your perfect journey.
          </p>

          <div className="enquiry-benefits">
            <div>{"\u2713"} Personalized travel packages</div>
            <div>{"\u2713"} Budget-friendly planning</div>
            <div>{"\u2713"} Dedicated travel assistance</div>
            <div>{"\u2713"} No booking commitment</div>
          </div>

          <div className="enquiry-destinations">
            {[
              "Maldives",
              "Switzerland",
              "Bali",
              "Kashmir",
              "Dubai",
              "Thailand",
            ].map((destination) => (
              <button
                type="button"
                key={destination}
                onClick={() =>
                  setForm({
                    ...form,
                    destination,
                  })
                }
              >
                {destination}
              </button>
            ))}
          </div>

        </div>

        <div className="enquiry-card">

          {reference ? (
            <div className="enquiry-success">

              <div className="success-icon">
                {"\u2713"}
              </div>

              <h2>You're one step closer!</h2>

              <p>
                Your travel enquiry has been received.
                The team at {agency.agency_name} will get back to you.
              </p>

              <div className="reference-box">
                Your enquiry reference
                <strong>{reference}</strong>
              </div>

              <button
                className="enquiry-submit"
                onClick={() => {
                  setReference("");
                  setCaptchaToken("");
                  setError("");
                }}
              >
                Plan Another Trip
              </button>

            </div>
          ) : (
            <>
              <div className="enquiry-tag">
                LET'S PLAN YOUR TRIP
              </div>

              <h2>Where to next?</h2>

              <p className="enquiry-subtitle">
                Share your travel requirements below.
              </p>

              <form
                onSubmit={submitEnquiry}
                className="enquiry-form"
              >

                <label>
                  Full name
                  <input
                    required
                    minLength={2}
                    maxLength={100}
                    placeholder="Enter your full name"
                    value={form.name}
                    onChange={(e) =>
                      setForm({
                        ...form,
                        name: e.target.value,
                      })
                    }
                  />
                </label>

                <div className="enquiry-grid">

                  <label>
                    Email address
                    <input
                      required
                      type="email"
                      placeholder="you@example.com"
                      value={form.email}
                      onChange={(e) =>
                        setForm({
                          ...form,
                          email: e.target.value,
                        })
                      }
                    />
                  </label>

                  <label>
                    Phone number
                    <input
                      required
                      type="tel"
                      minLength={7}
                      maxLength={20}
                      placeholder="+91 9876543210"
                      value={form.phone}
                      onChange={(e) =>
                        setForm({
                          ...form,
                          phone: e.target.value,
                        })
                      }
                    />
                  </label>

                </div>

                <label>
                  Dream destination
                  <input
                    required
                    minLength={2}
                    maxLength={150}
                    placeholder="Where would you like to go?"
                    value={form.destination}
                    onChange={(e) =>
                      setForm({
                        ...form,
                        destination: e.target.value,
                      })
                    }
                  />
                </label>

                <div className="enquiry-grid">

                  <label>
                    Number of travellers
                    <input
                      required
                      type="number"
                      min={1}
                      max={100}
                      value={form.travellers}
                      onChange={(e) =>
                        setForm({
                          ...form,
                          travellers: Number(e.target.value),
                        })
                      }
                    />
                  </label>

                  <label>
                    Total budget (INR)
                    <input
                      required
                      type="number"
                      min={1}
                      max={100000000}
                      value={form.budget}
                      onChange={(e) =>
                        setForm({
                          ...form,
                          budget: Number(e.target.value),
                        })
                      }
                    />
                  </label>

                </div>

                <label>
                  Preferred travel date (optional)
                  <input
                    type="date"
                    value={form.travel_date}
                    onChange={(e) =>
                      setForm({
                        ...form,
                        travel_date: e.target.value,
                      })
                    }
                  />
                </label>

                <label className="enquiry-consent">
                  <input
                    type="checkbox"
                    required
                    checked={form.consent}
                    onChange={(e) =>
                      setForm({
                        ...form,
                        consent: e.target.checked,
                      })
                    }
                  />

                  <span>
                    I agree to be contacted by {agency.agency_name} regarding
                    this travel enquiry using the
                    information provided.
                  </span>
                </label>

                <div className="enquiry-captcha">

                  <p className="captcha-label">
                    Security verification
                  </p>

                  {SITE_KEY ? (
                    <Turnstile
                      ref={turnstileRef}
                      siteKey={SITE_KEY}
                      options={{
                        theme: "light",
                        size: "flexible",
                      }}
                      onSuccess={(token) => {
                        setCaptchaToken(token);
                      }}
                      onExpire={() => {
                        setCaptchaToken("");
                        turnstileRef.current?.reset();
                      }}
                      onError={() => {
                        setCaptchaToken("");
                        setError(
                          "Security verification failed. Please try again."
                        );
                      }}
                    />
                  ) : (
                    <div className="enquiry-error">
                      Security verification is unavailable.
                    </div>
                  )}

                </div>

                {error && (
                  <div className="enquiry-error">
                    {error}
                  </div>
                )}

                <button
                  className="enquiry-submit"
                  disabled={
                    loading ||
                    !captchaToken ||
                    !form.consent
                  }
                  type="submit"
                >
                  {loading
                    ? "Submitting your enquiry..."
                    : !captchaToken
                    ? "Waiting for security verification..."
                    : "Plan My Trip \u2192"}
                </button>

                <p className="enquiry-footer">
                  No payment or booking commitment required.
                </p>

              </form>
            </>
          )}

        </div>
      </section>

      <footer className="enquiry-bottom">
        Powered by TravelIQ {"\u00B7"} Travel Business Automation
      </footer>

    </main>
  );
}
