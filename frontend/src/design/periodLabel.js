export function periodLabel(period) {
  return period <= 0 ? `2025 Q${period + 4}` : `Round ${period}`;
}
