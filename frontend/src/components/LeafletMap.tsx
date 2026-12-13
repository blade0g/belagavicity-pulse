"use client";

import { useEffect } from "react";
import { MapContainer, TileLayer, Marker, Popup, Polygon, Polyline, CircleMarker, useMap } from "react-leaflet";
import L from "leaflet";
import "leaflet/dist/leaflet.css";
import markerIcon from "leaflet/dist/images/marker-icon.png";
import markerIcon2x from "leaflet/dist/images/marker-icon-2x.png";
import markerShadow from "leaflet/dist/images/marker-shadow.png";
import type { MapLine, MapMarker, MapPolygon, MapLegendItem } from "./MapboxMap";
import { CITY } from "@/lib/city";

// Marker icons are bundled locally (no CDN dependency, works offline)
// Bundlers expose imported images either as a string URL or as { src } / { default }
const assetUrl = (m: unknown): string => {
  const x = m as { src?: string; default?: unknown } | string;
  if (typeof x === "string") return x;
  if (x?.src) return x.src;
  return assetUrl(x?.default);
};
const defaultIcon = L.icon({
  iconUrl: assetUrl(markerIcon),
  iconRetinaUrl: assetUrl(markerIcon2x),
  shadowUrl: assetUrl(markerShadow),
  iconSize: [25, 41],
  iconAnchor: [12, 41],
});
L.Marker.prototype.options.icon = defaultIcon;

function MapUpdater({ center, zoom }: { center: [number, number]; zoom: number }) {
  const map = useMap();
  useEffect(() => {
    map.setView([center[1], center[0]], zoom);
  }, [center, zoom, map]);
  return null;
}

interface LeafletMapProps {
  center?: [number, number];
  zoom?: number;
  markers?: MapMarker[];
  lines?: MapLine[];
  polygons?: MapPolygon[];
  heatmapPoints?: { lat: number; lng: number; weight: number }[];
  className?: string;
  legendItems?: MapLegendItem[];
}

export default function LeafletMap({
  center = CITY.center,
  zoom = 11,
  markers = [],
  lines = [],
  polygons = [],
  heatmapPoints = [],
  className = "h-full w-full",
  legendItems = [],
}: LeafletMapProps) {
  return (
    <div className={`relative ${className}`}>
      <MapContainer
        center={[center[1], center[0]]}
        zoom={zoom}
        className="h-full w-full rounded-xl"
        style={{ background: "#0b0f19" }}
      >
        <TileLayer
          attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>'
          url="https://{s}.basemaps.cartocdn.com/dark_all/{z}/{x}/{y}{r}.png"
        />
        <MapUpdater center={center} zoom={zoom} />

        {polygons.map((poly) => (
          <Polygon
            key={poly.id}
            positions={poly.coordinates[0].map(([lng, lat]) => [lat, lng] as [number, number])}
            pathOptions={{
              color: poly.lineColor || "#c8ff3d",
              fillColor: poly.fillColor || "#c8ff3d",
              fillOpacity: poly.fillOpacity ?? 0.45,
              weight: 2,
            }}
          >
            {poly.popup && (
              <Popup>
                <div dangerouslySetInnerHTML={{ __html: poly.popup }} />
              </Popup>
            )}
          </Polygon>
        ))}

        {lines.map((line) => (
          <Polyline
            key={line.id}
            positions={line.coordinates.map(([lng, lat]) => [lat, lng] as [number, number])}
            pathOptions={{
              color: line.color || "#c8ff3d",
              weight: line.width || 4,
            }}
          />
        ))}

        {heatmapPoints.map((p, i) => (
          <CircleMarker
            key={`heat-${i}`}
            center={[p.lat, p.lng]}
            radius={8 + p.weight * 20}
            pathOptions={{
              color: p.weight > 0.7 ? "#ef4444" : p.weight > 0.45 ? "#f59e0b" : "#c8ff3d",
              fillColor: p.weight > 0.7 ? "#ef4444" : p.weight > 0.45 ? "#f59e0b" : "#c8ff3d",
              fillOpacity: 0.5,
              weight: 1,
            }}
          />
        ))}

        {markers.map((m) => (
          <Marker key={m.id} position={[m.lat, m.lng]}>
            {m.popup && <Popup><div dangerouslySetInnerHTML={{ __html: m.popup }} /></Popup>}
          </Marker>
        ))}
      </MapContainer>
      {legendItems.length > 0 && (
        <div className="absolute bottom-3 left-3 z-[1000] rounded-lg border border-border bg-card/95 p-3 text-xs shadow-lg">
          <p className="font-medium text-slate-300 mb-2">Today&apos;s Supply Status</p>
          <div className="space-y-1.5">
            {legendItems.map((item) => (
              <div key={item.label} className="flex items-center gap-2 text-slate-400">
                <span className="w-3 h-3 rounded-sm border border-white/20" style={{ backgroundColor: item.color }} />
                {item.label}
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
