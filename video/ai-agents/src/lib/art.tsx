import React from "react";

/** Нарисованные товары (вместо стоковых фото) */
export const Product: React.FC<{ kind: number; size: number }> = ({ kind, size }) => {
  const g = `pg${kind}`;
  const bg = [["#17356f", "#2b7bff"], ["#33206b", "#8b6bff"], ["#0b4d5c", "#19b8c9"], ["#6b4310", "#d99a32"]][kind % 4];
  return (
    <svg width={size} height={size} viewBox="0 0 200 200" style={{ display: "block", borderRadius: size * 0.08 }}>
      <defs><linearGradient id={g} x1="0" y1="0" x2="1" y2="1"><stop offset="0" stopColor={bg[0]} /><stop offset="1" stopColor={bg[1]} /></linearGradient></defs>
      <rect width="200" height="200" fill={`url(#${g})`} />
      <circle cx="150" cy="50" r="70" fill="white" opacity="0.08" />
      <ellipse cx="100" cy="162" rx="68" ry="10" fill="black" opacity="0.28" />
      {kind % 4 === 0 ? (
        <g><path d="M28 130 C30 100 40 80 55 78 C65 100 85 100 100 88 L128 112 C150 122 176 122 178 142 L178 148 L30 148 Z" fill="white" /><rect x="28" y="146" width="152" height="14" rx="7" fill="#35e8ff" /><path d="M96 94 l-10 12 M108 102 l-10 12 M120 110 l-10 12" stroke="#2b7bff" strokeWidth="5" strokeLinecap="round" /></g>
      ) : kind % 4 === 1 ? (
        <g fill="none" stroke="white" strokeWidth="13"><path d="M48 118 C40 30 160 30 152 118" /><rect x="34" y="104" width="34" height="54" rx="15" fill="#dff6ff" stroke="none" /><rect x="132" y="104" width="34" height="54" rx="15" fill="#dff6ff" stroke="none" /></g>
      ) : kind % 4 === 2 ? (
        <g><path d="M72 72 C72 30 128 30 128 72" fill="none" stroke="white" strokeWidth="9" /><path d="M48 66 L152 66 L164 158 L36 158 Z" fill="white" /><circle cx="100" cy="108" r="18" fill="#19b8c9" /></g>
      ) : (
        <g><rect x="80" y="28" width="40" height="144" rx="8" fill="#dff6ff" /><rect x="58" y="58" width="84" height="84" rx="24" fill="#0a1a34" stroke="white" strokeWidth="6" /><path d="M100 76 V102 L118 112" stroke="#35e8ff" strokeWidth="7" fill="none" strokeLinecap="round" /></g>
      )}
    </svg>
  );
};

export const AgentIcon: React.FC<{ size: number; t: number; c?: string }> = ({ size, t, c = "#35e8ff" }) => (
  <svg width={size} height={size} viewBox="-50 -50 100 100" style={{ filter: `drop-shadow(0 0 12px ${c})`, overflow: "visible" }}>
    <circle r="44" fill="none" stroke={c} strokeWidth="2" strokeDasharray="60 30" transform={`rotate(${t * 90})`} />
    <circle r="34" fill="none" stroke="#2b7bff" strokeWidth="3" strokeDasharray="20 18" transform={`rotate(${-t * 130})`} />
    <path d="M0 -24 L21 -12 L21 12 L0 24 L-21 12 L-21 -12 Z" fill={c} opacity="0.9" />
    <circle cx="-7" cy="-2" r="4" fill="#04121f" /><circle cx="7" cy="-2" r="4" fill="#04121f" /><rect x="-8" y="8" width="16" height="3" rx="1.5" fill="#04121f" />
  </svg>
);
