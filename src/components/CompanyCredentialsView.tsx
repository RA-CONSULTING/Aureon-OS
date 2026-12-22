import { useState } from 'react';
import { Award, Building2, Check, Copy, ExternalLink, Globe, ShieldCheck, Users } from 'lucide-react';
import { COMPANY_METADATA } from '../companyMetadata';

export function CompanyCredentialsView() {
  const [copiedCitation, setCopiedCitation] = useState(false);

  async function handleCopyCitation() {
    try {
      await navigator.clipboard.writeText(COMPANY_METADATA.citationCff);
      setCopiedCitation(true);
      setTimeout(() => setCopiedCitation(false), 1800);
    } catch {
      // Clipboard blocked
    }
  }

  return (
    <div className="space-y-6">
      {/* Corporate Identity Brand Glass Header */}
      <section className="aureon-glass-hero p-6">
        <div aria-hidden="true" className="aureon-specular-gold pointer-events-none absolute inset-x-0 top-0 h-px" />
        <div className="flex flex-wrap items-start justify-between gap-4 border-b border-[#24435a]/55 pb-5">
          <div className="flex flex-wrap items-start gap-4">
            <div className="flex items-center gap-2.5">
              <img
                src={COMPANY_METADATA.brandAssets.zorzaLogoUrl}
                alt={COMPANY_METADATA.tradingName}
                className="h-14 w-24 rounded-lg border border-[#e5be67]/35 bg-[#050d14] object-contain p-1"
              />
              <img
                src={COMPANY_METADATA.brandAssets.raConsultingLogoUrl}
                alt={COMPANY_METADATA.registeredName}
                className="h-14 w-16 rounded-lg border border-[#244359] bg-[#050d14] object-cover"
              />
            </div>
            <div>
              <div className="font-mono text-xs text-[#e5be67]">
                {COMPANY_METADATA.tradingName} · {COMPANY_METADATA.researchIdentity}
              </div>
              <h1 className="mt-1.5 text-2xl font-bold tracking-tight text-[#edf4f7]">
                {COMPANY_METADATA.registeredName}
              </h1>
              <p className="mt-1.5 max-w-3xl text-xs leading-relaxed text-[#8ea6b5]">
                Registered in Northern Ireland ({COMPANY_METADATA.registry}, Company No.{' '}
                <span className="font-mono font-semibold text-[#edf4f7]">{COMPANY_METADATA.companyNumber}</span>).
                Trading as <strong className="text-[#edf4f7]">{COMPANY_METADATA.tradingName}</strong>, with Harmonic
                Nexus Core (HNC) research published under{' '}
                <strong className="text-[#edf4f7]">{COMPANY_METADATA.researchIdentity}</strong>.
              </p>
            </div>
          </div>

          <div className="flex flex-wrap items-center gap-2">
            <a
              href={COMPANY_METADATA.registryUrl}
              target="_blank"
              rel="noopener noreferrer"
              className="inline-flex items-center gap-1.5 whitespace-nowrap rounded-md border border-[#2a4559] bg-[#0f202e] px-3.5 py-2 text-xs font-medium text-[#edf4f7] transition hover:border-[#4fd1b5]"
            >
              Verify NI696693 on Companies House
              <ExternalLink className="h-3.5 w-3.5" />
            </a>
            <a
              href={COMPANY_METADATA.website}
              target="_blank"
              rel="noopener noreferrer"
              className="inline-flex items-center gap-1.5 whitespace-nowrap rounded-md bg-[#e5be67] px-3.5 py-2 text-xs font-semibold text-[#061119] transition hover:bg-[#f0ce81]"
            >
              <Globe className="h-3.5 w-3.5" />
              aureonzorzatechnologies.pl
            </a>
          </div>
        </div>

        {/* 4-Column Executive Registry Strip */}
        <div className="mt-5 grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
          <div className="border-r border-[#142635] pr-4 last:border-r-0">
            <div className="text-xs text-[#8ea6b5]">Companies House Number</div>
            <div className="mt-1.5 font-mono text-lg font-semibold tabular-nums text-[#4fd1b5]">
              {COMPANY_METADATA.companyNumber}
            </div>
            <div className="mt-0.5 text-xs text-[#8ea6b5]">Status: {COMPANY_METADATA.status}</div>
          </div>

          <div className="border-r border-[#142635] pr-4 last:border-r-0">
            <div className="text-xs text-[#8ea6b5]">Director</div>
            <div className="mt-1.5 text-lg font-semibold text-[#edf4f7]">{COMPANY_METADATA.director}</div>
            <div className="mt-0.5 text-xs text-[#8ea6b5]">{COMPANY_METADATA.registeredOffice}</div>
          </div>

          <div className="border-r border-[#142635] pr-4 last:border-r-0">
            <div className="text-xs text-[#8ea6b5]">Government Recognition</div>
            <div className="mt-1.5 text-lg font-semibold text-[#e5be67]">Innovate NI Silver</div>
            <div className="mt-0.5 text-xs text-[#8ea6b5]">Awarded {COMPANY_METADATA.recognition.date}</div>
          </div>

          <div>
            <div className="text-xs text-[#8ea6b5]">Platform Release Boundary</div>
            <div className="mt-1.5 font-mono text-lg font-semibold text-amber-400">
              v{COMPANY_METADATA.version} · {COMPANY_METADATA.releaseBoundary}
            </div>
            <div className="mt-0.5 text-xs text-[#8ea6b5]">{COMPANY_METADATA.license} License</div>
          </div>
        </div>
      </section>

      {/* Official Corporate Registry Table + Innovate NI Credential */}
      <section className="grid grid-cols-1 gap-6 xl:grid-cols-12">
        <div className="rounded-lg border border-[#1a2f40] bg-[#0b1823] p-6 xl:col-span-7">
          <h2 className="flex items-center gap-2 border-b border-[#1a2f40] pb-3 text-sm font-semibold text-[#edf4f7]">
            <Building2 className="h-4 w-4 text-[#4fd1b5]" />
            Verified Corporate Registry Metadata
          </h2>

          <dl className="mt-2 divide-y divide-[#132433] text-xs">
            {[
              ['Registered Legal Name', COMPANY_METADATA.registeredName],
              ['Company Number', `${COMPANY_METADATA.companyNumber} (${COMPANY_METADATA.registry})`],
              ['Company Status', COMPANY_METADATA.status],
              ['Registered Office', COMPANY_METADATA.registeredOffice],
              ['Director', COMPANY_METADATA.director],
              ['Technology Brand / Trading Name', COMPANY_METADATA.tradingName],
              ['Research Identity', COMPANY_METADATA.researchIdentity],
              ['Official Website', COMPANY_METADATA.website],
              ['Source Repository', COMPANY_METADATA.repositoryUrl],
              ['License & Rights Holder', `${COMPANY_METADATA.license} · ${COMPANY_METADATA.copyright}`],
            ].map(([label, value]) => (
              <div key={label} className="grid grid-cols-1 gap-1 py-2.5 sm:grid-cols-12">
                <dt className="text-[#8ea6b5] sm:col-span-5">{label}</dt>
                <dd className="font-mono text-[#edf4f7] sm:col-span-7 break-all">{value}</dd>
              </div>
            ))}
          </dl>
        </div>

        <div className="flex flex-col space-y-6 xl:col-span-5">
          {/* Innovate NI Silver Level Credential */}
          <div className="rounded-lg border border-[#1a2f40] bg-[#0b1823] p-6">
            <h2 className="flex items-center gap-2 border-b border-[#1a2f40] pb-3 text-sm font-semibold text-[#edf4f7]">
              <Award className="h-4 w-4 text-[#e5be67]" />
              {COMPANY_METADATA.recognition.award}
            </h2>
            <div className="mt-3 space-y-2.5 text-xs leading-relaxed text-[#a9bfcd]">
              <img
                src={COMPANY_METADATA.brandAssets.innovateNiBadgeUrl}
                alt="Certificate of Recognition — Silver Level Innovator"
                className="w-full rounded-lg border border-[#213b4f] object-cover"
              />
              <p>{COMPANY_METADATA.recognition.summary}</p>
              <div className="border-t border-[#142635] pt-2.5 space-y-1">
                <div>
                  <span className="text-[#8ea6b5]">Framework:</span>{' '}
                  <span className="text-[#edf4f7]">{COMPANY_METADATA.recognition.framework}</span>
                </div>
                <div>
                  <span className="text-[#8ea6b5]">Issued by:</span>{' '}
                  <span className="text-[#edf4f7]">{COMPANY_METADATA.recognition.issuer}</span>
                </div>
                <div>
                  <span className="text-[#8ea6b5]">Signed by:</span>{' '}
                  <span className="text-[#e5be67]">{COMPANY_METADATA.recognition.signatory}</span>
                </div>
                <div>
                  <span className="text-[#8ea6b5]">Date:</span>{' '}
                  <span className="font-mono text-[#edf4f7]">{COMPANY_METADATA.recognition.date}</span>
                </div>
              </div>
            </div>
          </div>

          {/* Community & Research Reach */}
          <div className="rounded-lg border border-[#1a2f40] bg-[#0b1823] p-6">
            <h2 className="flex items-center gap-2 border-b border-[#1a2f40] pb-3 text-sm font-semibold text-[#edf4f7]">
              <Users className="h-4 w-4 text-[#4fd1b5]" />
              Community &amp; Open-Source Reach
            </h2>
            <div className="mt-3 space-y-3 text-xs leading-relaxed text-[#a9bfcd]">
              <p>
                Supporter of <strong className="text-[#edf4f7]">{COMPANY_METADATA.community.program}</strong> and the{' '}
                <strong className="text-[#edf4f7]">{COMPANY_METADATA.community.event}</strong> alongside{' '}
                {COMPANY_METADATA.community.coSupporters.join(', ')}.
              </p>
              <div className="grid grid-cols-2 gap-3 border-t border-[#142635] pt-3 font-mono tabular-nums">
                <div>
                  <div className="font-sans text-[11px] text-[#8ea6b5]">Unique GitHub Cloners</div>
                  <div className="mt-0.5 text-base font-semibold text-[#edf4f7]">
                    {COMPANY_METADATA.researchArtifacts.githubUniqueCloners.toLocaleString()}
                  </div>
                </div>
                <div>
                  <div className="font-sans text-[11px] text-[#8ea6b5]">Total Clone Operations</div>
                  <div className="mt-0.5 text-base font-semibold text-[#4fd1b5]">
                    {COMPANY_METADATA.researchArtifacts.githubCloneOperations.toLocaleString()}
                  </div>
                </div>
              </div>
              <div className="flex flex-wrap gap-3 border-t border-[#142635] pt-3 font-mono text-[11px]">
                <a
                  href={COMPANY_METADATA.researchArtifacts.modelUrl}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="inline-flex items-center gap-1 text-[#4fd1b5] hover:underline"
                >
                  {COMPANY_METADATA.researchArtifacts.modelName} <ExternalLink className="h-3 w-3" />
                </a>
                <a
                  href={COMPANY_METADATA.researchArtifacts.spaceUrl}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="inline-flex items-center gap-1 text-[#e5be67] hover:underline"
                >
                  {COMPANY_METADATA.researchArtifacts.spaceName} <ExternalLink className="h-3 w-3" />
                </a>
                <a
                  href={COMPANY_METADATA.repositoryUrl}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="inline-flex items-center gap-1 text-[#edf4f7] hover:underline"
                >
                  RA-CONSULTING/Aureon-OS <ExternalLink className="h-3 w-3" />
                </a>
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* CITATION.cff & Legal Governance Boundary */}
      <section className="rounded-lg border border-[#1a2f40] bg-[#0b1823] p-6">
        <div className="flex flex-wrap items-center justify-between gap-3 border-b border-[#1a2f40] pb-3">
          <h2 className="flex items-center gap-2 text-sm font-semibold text-[#edf4f7]">
            <ShieldCheck className="h-4 w-4 text-[#4fd1b5]" />
            Canonical Software Citation (CITATION.cff) &amp; Governance Boundary
          </h2>
          <button
            type="button"
            onClick={() => void handleCopyCitation()}
            className="inline-flex items-center gap-1.5 whitespace-nowrap rounded border border-[#2a4559] bg-[#061119] px-3 py-1.5 font-mono text-[11px] text-[#edf4f7] hover:border-[#4fd1b5]"
          >
            {copiedCitation ? (
              <>
                <Check className="h-3.5 w-3.5 text-[#4fd1b5]" />
                Copied CITATION.cff
              </>
            ) : (
              <>
                <Copy className="h-3.5 w-3.5" />
                Copy Citation
              </>
            )}
          </button>
        </div>

        <pre className="mt-3 overflow-x-auto rounded border border-[#142635] bg-[#061119] p-4 font-mono text-[11px] leading-relaxed text-[#cfe0ea]">
          {COMPANY_METADATA.citationCff}
        </pre>

        <p className="mt-3 text-xs text-[#8ea6b5]">{COMPANY_METADATA.disclaimer}</p>
      </section>
    </div>
  );
}
