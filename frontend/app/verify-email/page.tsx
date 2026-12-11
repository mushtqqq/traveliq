
"use client";

import { useEffect, useRef, useState } from "react";
import Link from "next/link";

import {
  Plane,
  ShieldCheck,
  ShieldAlert,
  Loader2,
  ArrowRight,
  RefreshCw,
  LockKeyhole,
  MailCheck,
  WifiOff
} from "lucide-react";

import styles from "./verification.module.css";

const API =
  process.env.NEXT_PUBLIC_API_URL ||
  "http://localhost:8000";

type VerificationState =
  | "loading"
  | "ready"
  | "success"
  | "invalid"
  | "error";

export default function VerifyEmailPage() {

  const [status, setStatus] =
    useState<VerificationState>("loading");

  const [purpose, setPurpose] = useState("");
  const [token, setToken] = useState("");

  const busy = useRef(false);

  useEffect(() => {

    const params = new URLSearchParams(
      window.location.search
    );

    const value = params.get("token");

    if (!value || value.length > 256) {
      setStatus("invalid");
      return;
    }

    setToken(value);
    setStatus("ready");

    // Remove sensitive token from browser URL.
    window.history.replaceState(
      null,
      "",
      window.location.pathname
    );

  }, []);

  async function verifyEmail() {

    if (!token || busy.current) return;

    busy.current = true;
    setStatus("loading");

    try {

      const response = await fetch(
        `${API.replace(/\/$/, "")}/verification/confirm`,
        {
          method: "POST",
          headers: {
            "Content-Type": "application/json"
          },
          body: JSON.stringify({ token }),
          cache: "no-store",
          credentials: "omit",
          referrerPolicy: "no-referrer"
        }
      );

      if (
        response.status === 400 ||
        response.status === 422
      ) {
        setStatus("invalid");
        setToken("");
        return;
      }

      if (!response.ok) {
        setStatus("error");
        return;
      }

      const data = await response.json();

      if (!data.success) {
        setStatus("error");
        return;
      }

      setPurpose(data.purpose || "");
      setToken("");
      setStatus("success");

    } catch {
      setStatus("error");
    } finally {
      busy.current = false;
    }
  }

  return (

    <main className={styles.screen}>

      <div className={styles.glowOne} />
      <div className={styles.glowTwo} />

      <header className={styles.header}>

        <Link href="/" className={styles.brand}>

          <div className={styles.brandIcon}>
            <Plane size={24} />
          </div>

          <span>Travel<span>IQ</span></span>

        </Link>

        <div className={styles.secureBadge}>
          <LockKeyhole size={14} />
          Secure verification
        </div>

      </header>

      <section className={styles.content}>

        <div className={styles.card}>

          <div className={styles.eyebrow}>
            TRAVELIQ ACCOUNT SECURITY
          </div>

          {status === "loading" && (
            <>
              <div className={styles.iconBox}>
                <Loader2
                  size={42}
                  className={styles.spinner}
                />
              </div>

              <h1>Verifying your email</h1>

              <p>
                Please wait while we securely
                process your verification.
              </p>

              <div className={styles.progress}>
                <span />
              </div>
            </>
          )}

          {status === "ready" && (
            <>
              <div className={styles.iconBox}>
                <MailCheck size={42} />
              </div>

              <h1>Verify your email</h1>

              <p>
                Confirm your email address to
                complete the verification process
                and secure your TravelIQ experience.
              </p>

              <button
                className={styles.primaryButton}
                onClick={verifyEmail}
              >
                Verify email address
                <ArrowRight size={18} />
              </button>
            </>
          )}

          {status === "success" && (
            <>
              <div className={styles.successIcon}>
                <ShieldCheck size={44} />
              </div>

              <div className={styles.successBadge}>
                VERIFICATION COMPLETE
              </div>

              <h1>Email verified successfully!</h1>

              <p>
                {purpose === "notification"
                  ? "Your agency notification email has been successfully verified."
                  : "Your account email has been successfully verified."}
              </p>

              <div className={styles.successMessage}>
                <ShieldCheck size={20} />
                Your email verification is complete.
              </div>

              <Link
                href="/"
                className={styles.primaryButton}
              >
                Continue to dashboard
                <ArrowRight size={18} />
              </Link>
            </>
          )}

          {status === "invalid" && (
            <>
              <div className={styles.errorIcon}>
                <ShieldAlert size={44} />
              </div>

              <h1>Verification link unavailable</h1>

              <p>
                This verification link is invalid,
                expired or has already been used.
              </p>

              <div className={styles.notice}>
                Return to TravelIQ and request a
                new verification email if needed.
              </div>

              <Link
                href="/"
                className={styles.primaryButton}
              >
                Return to TravelIQ
                <ArrowRight size={18} />
              </Link>
            </>
          )}

          {status === "error" && (
            <>
              <div className={styles.errorIcon}>
                <WifiOff size={42} />
              </div>

              <h1>Unable to verify email</h1>

              <p>
                We could not complete verification
                right now. Please try again shortly.
              </p>

              <button
                className={styles.primaryButton}
                onClick={verifyEmail}
              >
                Try again
                <RefreshCw size={18} />
              </button>

              <Link
                href="/"
                className={styles.secondaryLink}
              >
                Return to TravelIQ
              </Link>
            </>
          )}

          <div className={styles.securityFooter}>
            <LockKeyhole size={14} />
            Protected by TravelIQ Security
          </div>

        </div>

        <div className={styles.bottomText}>
          Intelligent travel management.
          Built for modern travel businesses.
        </div>

      </section>

      <footer className={styles.footer}>
        © {new Date().getFullYear()} TravelIQ.
        All rights reserved.
      </footer>

    </main>
  );
}
