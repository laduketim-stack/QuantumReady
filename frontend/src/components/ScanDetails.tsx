import type { ReactNode } from 'react'
import { ChevronRight, Clock3, Globe, LockKeyhole, ShieldCheck } from 'lucide-react'
import { certificateDate, expiration, keySummary, type Scan } from '../scan'

type Props = {
  hostname: string
  scan: Scan
}

function ExpirationBadge({ scan }: { scan: Scan }) {
  const { text, style } = expiration(scan)
  return (
    <span className={`inline-flex w-fit items-center gap-2 rounded-full px-3 py-1 text-xs font-semibold ${style}`}>
      <span aria-hidden="true" className="size-1.5 rounded-full bg-current" />
      {text}
    </span>
  )
}

function Field({ label, children }: { label: string, children: ReactNode }) {
  return (
    <div className="grid grid-cols-[40%_1fr] gap-2 md:block">
      <dt className="text-xs text-muted">{label}</dt>
      <dd className="min-w-0 wrap-anywhere md:mt-1">
        {children || <span className="text-muted">Not recorded</span>}
      </dd>
    </div>
  )
}

// Both the overview and the selected history row use these same fields.
export function ScanDetails({ hostname, scan }: Props) {
  const heading = 'mb-4 flex items-center gap-2 font-semibold [&>svg]:text-accent'
  return (
    <div className="
      grid divide-y divide-line bg-sidebar text-sm
      md:grid-cols-3 md:divide-x md:divide-y-0
    ">
      <section className="min-w-0 p-5">
        <h3 className={heading}>
          <LockKeyhole size={17} aria-hidden="true" /> Certificate
        </h3>
        <dl className="space-y-3">
          <Field label="Public key">{keySummary(scan, false)}</Field>
          <Field label="Curve">{scan.curve?.trim()}</Field>
          <Field label="Signature algorithm">{scan.signature_algorithm?.trim()}</Field>
          <Field label="Issuer">{scan.issuer?.trim()}</Field>
        </dl>
      </section>

      <section className="min-w-0 p-5">
        <h3 className={heading}>
          <Clock3 size={17} aria-hidden="true" /> Validity
        </h3>
        <dl className="space-y-3">
          <Field label="Valid from">{certificateDate(scan.not_valid_before_utc)}</Field>
          <Field label="Valid until">{certificateDate(scan.not_valid_after_utc)}</Field>
          <Field label="Expiration status">{scan.expiration_status || 'Unknown'}</Field>
          <Field label="Time remaining"><ExpirationBadge scan={scan} /></Field>
        </dl>
      </section>

      <section className="min-w-0 p-5">
        <h3 className={heading}>
          <Globe size={17} aria-hidden="true" /> Connection
        </h3>
        <dl className="space-y-3">
          <Field label="Hostname">{hostname}</Field>
          <Field label="TLS version">{scan.tls_version?.trim()}</Field>
          <Field label="Negotiated group">{scan.key_exchange?.trim()}</Field>
          <Field label="Scan ID">#{scan.id}</Field>
        </dl>
      </section>
    </div>
  )
}

export function CertificateBar({ hostname, scan }: Props) {
  return (
    <details className="group overflow-hidden rounded-2xl border border-line bg-card text-sm">
      <summary className="
        flex cursor-pointer list-none items-center gap-3 p-5
        hover:bg-accent/5 focus-visible:-outline-offset-2
        [&::-webkit-details-marker]:hidden
      ">
        <span className="flex min-w-0 flex-1 flex-col gap-3 md:flex-row md:items-center md:gap-5">
          <span className="flex min-w-0 flex-1 items-center gap-2">
            <ShieldCheck size={17} aria-hidden="true" className="shrink-0 text-muted" />
            <span className="text-muted">Issuer</span>
            <span className="truncate">{scan.issuer?.trim() || 'Not recorded'}</span>
          </span>

          {scan.not_valid_after_utc && (
            <span className="flex items-center gap-2">
              <Clock3 size={16} aria-hidden="true" className="text-muted" />
              <span className="text-muted">
                {scan.expiration_status === 'Expired' ? 'Expired' : 'Expires'}
              </span>
              {certificateDate(scan.not_valid_after_utc, true)}
            </span>
          )}

          <ExpirationBadge scan={scan} />
        </span>

        <ChevronRight size={16} aria-hidden="true" className="shrink-0 text-accent group-open:rotate-90" />
        <span className="sr-only">Latest certificate details</span>
      </summary>
      <div className="border-t border-line">
        <ScanDetails hostname={hostname} scan={scan} />
        <p className="bg-sidebar px-5 pb-5 text-xs text-muted">
          Expiration reflects the saved certificate when history was loaded.
        </p>
      </div>
    </details>
  )
}
