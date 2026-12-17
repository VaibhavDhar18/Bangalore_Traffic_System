// Seconds -> "m:ss"
export function formatTime(seconds) {
  const s = Math.max(0, Math.round(seconds));
  return `${Math.floor(s / 60)}:${String(s % 60).padStart(2, '0')}`;
}

// Traffic delay in seconds -> "+26 min" (empty when there is no delay)
export function formatDelay(seconds) {
  if (!seconds || seconds < 30) return '';
  const min = Math.round(seconds / 60);
  return min >= 60 ? `+${Math.floor(min / 60)} h ${min % 60} min` : `+${min} min`;
}

// Metres -> "620 m" / "2.1 km"
export function formatLength(meters) {
  if (!meters) return '';
  return meters >= 1000 ? `${(meters / 1000).toFixed(1)} km` : `${Math.round(meters)} m`;
}

// ISO time -> "3 h ago" / "4 days ago"
export function timeAgo(iso) {
  const t = Date.parse(iso);
  if (!t) return '';
  const min = Math.max(0, Math.round((Date.now() - t) / 60000));
  if (min < 60) return `${min} min ago`;
  const h = Math.round(min / 60);
  if (h < 48) return `${h} h ago`;
  return `${Math.round(h / 24)} days ago`;
}

// "From → To" location text for a TomTom incident
export function incidentLocation(incident) {
  const { from, to } = incident;
  if (from && to && from !== to) return `${from} → ${to}`;
  return from || to || '';
}
