import { useId } from "react";

// Keep in sync with public/aurora-mark.svg.
const RIBBONS = [
  { color: "#a78bfa", d: "M10 25 C 22 13, 36 31, 54 16" },
  { color: "#38bdf8", d: "M10 32 C 22 20, 36 38, 54 23" },
  { color: "#3ef2d8", d: "M10 39 C 22 27, 36 45, 54 30" },
];

export default function AuroraMark({ className = "h-7 w-7" }) {
  // Unique ids so several marks on one page don't share gradients.
  const id = useId().replace(/:/g, "");

  return (
    <svg viewBox="0 0 64 64" className={className} aria-hidden="true">
      <defs>
        <linearGradient id={`${id}-sky`} x1="0" y1="0" x2="0" y2="64" gradientUnits="userSpaceOnUse">
          <stop offset="0" stopColor="#101b27" />
          <stop offset="1" stopColor="#0a1017" />
        </linearGradient>
        {RIBBONS.map((r, i) => (
          <linearGradient key={i} id={`${id}-r${i}`} x1="10" y1="0" x2="54" y2="0" gradientUnits="userSpaceOnUse">
            <stop offset="0" stopColor={r.color} stopOpacity="0" />
            <stop offset=".3" stopColor={r.color} />
            <stop offset=".85" stopColor={r.color} />
            <stop offset="1" stopColor={r.color} stopOpacity=".35" />
          </linearGradient>
        ))}
        <filter id={`${id}-glow`} filterUnits="userSpaceOnUse" x="0" y="0" width="64" height="64">
          <feGaussianBlur stdDeviation="3" />
        </filter>
        <clipPath id={`${id}-tile`}>
          <rect width="64" height="64" rx="15" />
        </clipPath>
      </defs>
      <g clipPath={`url(#${id}-tile)`}>
        <rect width="64" height="64" fill={`url(#${id}-sky)`} />
        <g fill="none" strokeLinecap="round">
          <g filter={`url(#${id}-glow)`} opacity=".55" strokeWidth="7">
            {RIBBONS.map((r, i) => (
              <path key={i} stroke={`url(#${id}-r${i})`} d={r.d} />
            ))}
          </g>
          <g strokeWidth="4.5">
            {RIBBONS.map((r, i) => (
              <path key={i} stroke={`url(#${id}-r${i})`} d={r.d} />
            ))}
          </g>
        </g>
        <path fill="#05080c" d="M0 51 L11 44 L18 48 L29 39 L40 47 L48 43 L64 51 V64 H0 Z" />
      </g>
    </svg>
  );
}
