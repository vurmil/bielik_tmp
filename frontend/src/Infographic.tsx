import type { ReactNode } from "react";

const Phone = ({ children }: { children: ReactNode }) => (
  <>
    <rect className="paper" x="37" y="6" width="46" height="78" rx="7" />
    <path className="line" d="M55 12h10" />
    {children}
  </>
);

const HANDWRITING = "M0 8c5-12 11-10 7 0s2 6 6-4 9-8 6 2 3 6 7-5 9-6 6 3 3 5 8-4 8-5 6 2 4 4 8-2";

const STEPS: [string, ReactNode][] = [
  [
    "Bielik układa krótki tekst",
    <Phone key="1">
      <path className="line" d="M44 28h32M44 38h28M44 48h32M44 58h18" />
    </Phone>,
  ],
  [
    "Przepisujesz go na kartce",
    <g key="2">
      <rect className="paper" x="18" y="10" width="76" height="72" rx="2" />
      <path className="margin" d="M30 10v72" />
      <path className="ink" transform="translate(36 26)" d={HANDWRITING} />
      <path className="ink" transform="translate(36 46)" d={HANDWRITING} />
      <path className="pen" d="M88 49l16-24 7 5-16 24-9 5z" />
    </g>,
  ],
  [
    "Robisz zdjęcie i wysyłasz",
    <Phone key="3">
      <path className="ink" transform="translate(44 34) scale(.6)" d={HANDWRITING} />
      <path className="ink" transform="translate(44 46) scale(.6)" d={HANDWRITING} />
      <path className="margin" d="M42 30v-6h6M72 24h6v6M42 56v6h6M72 62h6v-6" />
      <circle className="pen" cx="60" cy="74" r="4.5" />
    </Phone>,
  ],
  [
    "Bielik uczy się czytać pismo",
    <g key="4">
      <path className="ink" d="M38 36c-8-9-22-2-20 11s16 11 20-1V34c0 12 0 20 6 21-7 2-9 11-1 12" />
      <path className="line" d="M53 46h16m-6-6 6 6-6 6" />
      <text x="92" y="59" textAnchor="middle">
        ą
      </text>
    </g>,
  ],
];

export const Infographic = () => (
  <>
    <ol className="steps">
      {STEPS.map(([label, art]) => (
        <li key={label}>
          <svg viewBox="0 0 120 90" aria-hidden="true">
            {art}
          </svg>
          {label}
        </li>
      ))}
    </ol>
    <ul className="facts">
      <li>
        <b>5–80</b> słów
      </li>
      <li>
        <b>0</b> kont i haseł
      </li>
      <li>
        <b>100 tys.</b> zdjęć to cel
      </li>
    </ul>
  </>
);
