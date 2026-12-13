/**
 * Central city configuration — Belagavi, Karnataka.
 * Single source of truth for map center, bounds, and civic entity names.
 * Keep in sync with backend/app/config.py.
 */

export const CITY = {
  name: "Belagavi",
  alias: "Belgaum",
  /** [lng, lat] — Nominatim place node, verified */
  center: [74.5069, 15.8573] as [number, number],
  centerLatLng: { lat: 15.8573, lng: 74.5069 },
  zoom: 12,
  /** Approximate metro bounds [minLng, minLat, maxLng, maxLat] */
  bounds: [74.30, 15.65, 74.72, 16.02] as [number, number, number, number],
  timezone: "Asia/Kolkata",
  waterAuthority: "Belagavi City Corporation / KUWS&DB / L&T",
  waterAuthorityShort: "KUWS&DB",
  busOperator: "NWKRTC",
  trafficPolice: "Belagavi City Traffic Police (North/South)",
  state: "Karnataka",
} as const;

export type CityConfig = typeof CITY;
