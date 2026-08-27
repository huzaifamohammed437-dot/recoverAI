import { useMemo } from "react";

/**
 * The Pulse — recoverAI's signature element.
 *
 * A heartbeat-monitor line whose shape encodes the health of the pipeline:
 * sharp, frequent spikes for a healthy book of business; the line
 * gradually flattens and dips as more revenue goes cold or overdue. Used
 * on the login screen (ambient, generic pulse) and on the dashboard
 * (driven by the real revenue-health score).
 *
 * score: 0-100. 100 = sharp lively pulse. 0 = near-flatline with a dip.
 */
export default function Pulse({ score = 70, width = 600, height = 80, stroke = "#E8A33D", className = "" }) {
  const path = useMemo(() => buildPulsePath(score, width, height), [score, width, height]);
  const flat = score < 25;

  return (
    <svg
      viewBox={`0 0 ${width} ${height}`}
      className={className}
      preserveAspectRatio="none"
      role="img"
      aria-label={`Pipeline pulse, health score ${score} out of 100`}
    >
      <path
        d={path}
        fill="none"
        stroke={stroke}
        strokeWidth={2}
        strokeLinecap="round"
        strokeLinejoin="round"
        className={flat ? "" : "animate-[dash_2.4s_ease-in-out_infinite]"}
      />
    </svg>
  );
}

function buildPulsePath(score, w, h) {
  const mid = h / 2;
  const amplitude = Math.max(4, (score / 100) * (h / 2 - 6));
  const segments = 6;
  const segW = w / segments;
  let d = `M0 ${mid}`;
  for (let i = 0; i < segments; i++) {
    const x0 = i * segW;
    const isBeat = i % 2 === 1;
    if (isBeat && score > 15) {
      d += ` L${x0 + segW * 0.25} ${mid}`;
      d += ` L${x0 + segW * 0.38} ${mid - amplitude * 1.6}`;
      d += ` L${x0 + segW * 0.5} ${mid + amplitude}`;
      d += ` L${x0 + segW * 0.62} ${mid}`;
      d += ` L${x0 + segW} ${mid}`;
    } else {
      const wobble = score < 25 ? Math.sin(i) * 2 : 0;
      d += ` L${x0 + segW} ${mid + wobble}`;
    }
  }
  return d;
}
