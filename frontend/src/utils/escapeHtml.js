const MAPA = { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' };

/** Escapa texto antes de meterlo en el HTML de impresión (evita XSS guardado). */
export const esc = (v) => String(v ?? '').replace(/[&<>"']/g, (c) => MAPA[c]);
