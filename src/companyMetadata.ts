export interface CompanyMetadata {
  registeredName: string;
  companyNumber: string;
  registry: string;
  registryUrl: string;
  status: string;
  registeredOffice: string;
  headquartersCoords: { lat: number; lng: number };
  director: string;
  tradingName: string;
  researchIdentity: string;
  website: string;
  repositoryUrl: string;
  license: string;
  copyright: string;
  version: string;
  releaseBoundary: 'HOLD';
  recognition: {
    award: string;
    framework: string;
    issuer: string;
    signatory: string;
    date: string;
    summary: string;
  };
  community: {
    program: string;
    event: string;
    coSupporters: string[];
  };
  researchArtifacts: {
    modelName: string;
    modelUrl: string;
    spaceName: string;
    spaceUrl: string;
    githubUniqueCloners: number;
    githubCloneOperations: number;
    githubPeriod: string;
  };
  brandAssets: {
    zorzaLogoUrl: string;
    raConsultingLogoUrl: string;
    innovateNiBadgeUrl: string;
    tradingOceanBackdropUrl: string;
    tradingHiveBackdropUrl: string;
    phiSealUrl: string;
  };
  disclaimer: string;
  citationCff: string;
}

export const COMPANY_METADATA: CompanyMetadata = {
  registeredName: 'R&A Consulting and Brokerage Services Ltd',
  companyNumber: 'NI696693',
  registry: 'Companies House, Northern Ireland',
  registryUrl: 'https://find-and-update.company-information.service.gov.uk/company/NI696693',
  status: 'Active',
  registeredOffice: 'Belfast, Northern Ireland, United Kingdom',
  headquartersCoords: { lat: 54.5973, lng: -5.9301 },
  director: 'Gary Anthony Leckey',
  tradingName: 'Aureon Zorza Technologies',
  researchIdentity: 'Aureon Institute',
  website: 'https://aureonzorzatechnologies.pl',
  repositoryUrl: 'https://github.com/RA-CONSULTING/Aureon-OS',
  license: 'MIT',
  copyright: '© 2025 R&A Consulting and Brokerage Services Ltd',
  version: '2.1.0',
  releaseBoundary: 'HOLD',
  recognition: {
    award: 'Certificate of Recognition — Silver Level Innovator',
    framework: 'Innovate NI Innovation Framework',
    issuer: 'Department for the Economy (with Tourism Northern Ireland and Innovation NI)',
    signatory: 'Dr Caoimhe Archibald MLA, Minister for the Economy',
    date: '21 July 2025',
    summary:
      'Independent, government-backed recognition of the company innovation practice behind Aureon OS and the Harmonic Nexus Core.',
  },
  community: {
    program: 'Street Soccer NI',
    event: 'Homeless World Cup (Norway 2025)',
    coSupporters: ['Choice', 'Simon Community', 'Housing Executive', 'Belfast Charitable Society'],
  },
  researchArtifacts: {
    modelName: 'Aureon 7B',
    modelUrl: 'https://huggingface.co/GaryLeckey/aureon-7b',
    spaceName: 'Aureon OS Public Space',
    spaceUrl: 'https://huggingface.co/spaces/GaryLeckey/aureon-os',
    githubUniqueCloners: 4559,
    githubCloneOperations: 51287,
    githubPeriod: 'Dec 2025 – Mar 2026',
  },
  brandAssets: {
    zorzaLogoUrl: '/brand/aureon-zorza-logo.webp',
    raConsultingLogoUrl: '/brand/ra-consulting-logo.jpg',
    innovateNiBadgeUrl: '/brand/innovate-ni-silver.webp',
    tradingOceanBackdropUrl: '/brand/trading-ai-ocean-map.webp',
    tradingHiveBackdropUrl: '/brand/aureon-trading-crypto-hive.webp',
    phiSealUrl: '/brand/aureon-phi-seal.svg',
  },
  disclaimer:
    'Nothing in this platform is an offer of securities or a promise of investment returns. Company registration and recognition details are verifiable public facts. Release boundary remains HOLD.',
  citationCff: `cff-version: 1.2.0
title: Aureon OS
version: 2.1.0
authors:
  - given-names: Gary Anthony
    family-names: Leckey
    affiliation: R&A Consulting and Brokerage Services Ltd (Companies House NI696693)
  - name: R&A Consulting and Brokerage Services Ltd
    city: Belfast
    region: Northern Ireland
    country: GB
    website: https://aureonzorzatechnologies.pl
license: MIT
repository-code: https://github.com/RA-CONSULTING/Aureon-OS`,
};
