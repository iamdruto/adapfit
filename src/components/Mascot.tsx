"use client";

import type { MascotState } from "@/lib/goals";

interface MascotProps {
  state: MascotState;
  speech?: string;
  size?: number;
}

export default function Mascot({ state, speech, size = 120 }: MascotProps) {
  return (
    <div className={`mascot-container mascot-${state}`}>
      <img
        src={`/mascot/${state}.png`}
        alt="AdapFit mascot"
        className="mascot-img"
        style={{ width: size, height: size }}
      />
      {speech && <div className="mascot-speech">{speech}</div>}
    </div>
  );
}
