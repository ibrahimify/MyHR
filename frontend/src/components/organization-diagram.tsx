"use client";
import { useEffect, useMemo, useRef, useState } from "react";
import { Minus, Plus, RotateCcw } from "lucide-react";
import { useLanguage } from "@/components/language-provider";
import { OrgUnit } from "@/lib/org-units";
import "./parity-visuals.css";

export function OrganizationDiagram({ units, selectedId, onSelect, onOpen }: { units: OrgUnit[]; selectedId: number | null; onSelect: (id: number) => void; onOpen?: (id: number) => void }) {
  const { t, language } = useLanguage();
  const [zoom, setZoom] = useState(1);
  const [collapsed, setCollapsed] = useState<Set<number>>(new Set());
  const viewport = useRef<HTMLDivElement>(null);
  const layout = useMemo(() => {
    const children = new Map<number, OrgUnit[]>();
    const ids = new Set(units.map(unit => unit.id));
    for (const unit of units) if (unit.parent_id !== null && ids.has(unit.parent_id)) children.set(unit.parent_id, [...(children.get(unit.parent_id) ?? []), unit]);
    const hidden = new Set<number>();
    for (const id of collapsed) {
      const visited = new Set([id]); const pending = [...(children.get(id) ?? [])];
      while (pending.length) { const unit = pending.pop()!; if (visited.has(unit.id)) continue; visited.add(unit.id); hidden.add(unit.id); pending.push(...(children.get(unit.id) ?? [])); }
    }
    const positions = new Map<number, { x: number; y: number; unit: OrgUnit }>();
    const visited = new Set<number>(); let leaf = 0;
    function place(unit: OrgUnit, depth: number): number {
      if (visited.has(unit.id)) return positions.get(unit.id)?.x ?? 24;
      visited.add(unit.id);
      const descendants = (children.get(unit.id) ?? []).filter(child => !visited.has(child.id) && !hidden.has(child.id)).map(child => place(child, depth + 1));
      const x = descendants.length ? (descendants[0] + descendants.at(-1)!) / 2 : 24 + leaf++ * 210;
      positions.set(unit.id, { x, y: 24 + depth * 140, unit }); return x;
    }
    for (const unit of units) if (!hidden.has(unit.id) && (unit.parent_id === null || !ids.has(unit.parent_id))) place(unit, 0);
    for (const unit of units) if (!hidden.has(unit.id) && !visited.has(unit.id)) place(unit, 0);
    return { nodes: [...positions.values()], positions, width: Math.max(420, leaf * 210 + 24), height: Math.max(440, ...[...positions.values()].map(node => node.y + 120)) };
  }, [units, collapsed]);
  useEffect(() => {
    const timer = window.setTimeout(() => {
      const element = viewport.current;
      const node = selectedId === null ? layout.nodes.find(node => node.unit.parent_id === null) : layout.positions.get(selectedId);
      if (element && node) element.scrollTo({ left: Math.max(0, (node.x + 90) * zoom - element.clientWidth / 2), top: Math.max(0, node.y * zoom - 24) });
    }, 0);
    return () => window.clearTimeout(timer);
  }, [layout, selectedId, zoom]);
  function exportDiagram() {
    const ns = "http://www.w3.org/2000/svg";
    const svg = document.createElementNS(ns, "svg");
    svg.setAttribute("xmlns", ns); svg.setAttribute("viewBox", `0 0 ${layout.width} ${layout.height}`);
    svg.setAttribute("width", String(layout.width)); svg.setAttribute("height", String(layout.height));
    const measure = document.createElement("canvas").getContext("2d");
    if (measure) measure.font = "12px Segoe UI, sans-serif";
    for (const { unit, x, y } of layout.nodes) {
      const parent = unit.parent_id === null ? null : layout.positions.get(unit.parent_id);
      if (parent) { const line = document.createElementNS(ns, "path"); line.setAttribute("d", `M${parent.x + 90},${parent.y + 92} V${parent.y + 116} H${x + 90} V${y}`); line.setAttribute("fill", "none"); line.setAttribute("stroke", "#62766b"); svg.append(line); }
      const box = document.createElementNS(ns, "rect"); for (const [key, value] of Object.entries({ x, y, width: 180, height: 92, rx: 10, fill: "#f3f8f2", stroke: "#365b43" })) box.setAttribute(key, String(value)); svg.append(box);
      for (const [index, label] of [unit.name, t(unit.unit_type.charAt(0).toUpperCase() + unit.unit_type.slice(1)), unit.head_name ?? t("Unassigned")].entries()) {
        const text = document.createElementNS(ns, "text"); const rtl = language === "ar";
        text.setAttribute("x", String(x + (rtl ? 168 : 12))); text.setAttribute("y", String(y + 23 + index * 23)); text.setAttribute("font-family", "Segoe UI, sans-serif"); text.setAttribute("font-size", "12"); text.setAttribute("fill", "#15271b"); text.setAttribute("direction", rtl ? "rtl" : "ltr"); text.setAttribute("text-anchor", "start");
        const characters = Array.from(label); let display = label;
        while (characters.length && (measure ? measure.measureText(display).width : display.length * 12) > 156) { characters.pop(); display = characters.join("") + "…"; }
        text.textContent = display;
        const title = document.createElementNS(ns, "title"); title.textContent = label; text.append(title); svg.append(text);
      }
    }
    const url = URL.createObjectURL(new Blob([new XMLSerializer().serializeToString(svg)], { type: "image/svg+xml;charset=utf-8" }));
    const link = document.createElement("a"); link.href = url; link.download = "myhr-organization.svg"; link.click(); window.setTimeout(() => URL.revokeObjectURL(url), 1000);
  }
  return <section className="organization-diagram" aria-label={t("Organization chart")}>
    <div className="diagram-tools"><button type="button" className="icon-button" aria-label={t("Zoom out")} disabled={zoom <= .001} onClick={() => setZoom(value => Math.max(.001, value - .25))}><Minus size={16} /></button><span aria-live="polite">{(Math.round(zoom * 1000) / 10).toLocaleString(language)}%</span><button type="button" className="icon-button" aria-label={t("Zoom in")} disabled={zoom >= 2} onClick={() => setZoom(value => Math.min(2, value + .25))}><Plus size={16} /></button><button type="button" className="icon-button" aria-label={t("Reset view")} onClick={() => { setZoom(1); setCollapsed(new Set()); viewport.current?.scrollTo({ left: 0, top: 0 }); }}><RotateCcw size={16} /></button></div>
    <div className="diagram-tools"><button type="button" className="button button-secondary" onClick={() => { const element = viewport.current; if (element) { setZoom(Math.max(.001, Math.min(2, element.clientWidth / layout.width, element.clientHeight / layout.height))); element.scrollTo({ left: 0, top: 0 }); } }}>{t("Fit to view")}</button><button type="button" className="button button-secondary" onClick={() => { const node = selectedId === null ? null : layout.positions.get(selectedId); const element = viewport.current; if (node && element) element.scrollTo({ left: Math.max(0, (node.x + 90) * zoom - element.clientWidth / 2), top: Math.max(0, (node.y + 46) * zoom - element.clientHeight / 2) }); }}>{t("Focus selected")}</button><button type="button" className="button button-secondary" disabled={selectedId === null} onClick={() => { if (selectedId !== null) setCollapsed(current => { const next = new Set(current); if (next.has(selectedId)) next.delete(selectedId); else next.add(selectedId); return next; }); }}>{t(selectedId !== null && collapsed.has(selectedId) ? "Expand selected" : "Collapse selected")}</button>{onOpen && <button type="button" className="button button-primary" disabled={selectedId === null} onClick={() => { if (selectedId !== null) onOpen(selectedId); }}>{t("Open profile")}</button>}<button type="button" className="button button-secondary" onClick={exportDiagram}>{t("Export diagram")}</button></div>
    <div className="diagram-viewport" ref={viewport} tabIndex={0} role="region" aria-label={t("Organization chart")} dir="ltr">
      <div className="diagram-stage" style={{ width: layout.width * zoom, height: layout.height * zoom }}><div style={{ position: "relative", width: layout.width, height: layout.height, transform: `scale(${zoom})`, transformOrigin: "top left" }}>
        <svg width={layout.width} height={layout.height} aria-hidden="true">{layout.nodes.map(node => { const parent = node.unit.parent_id === null ? null : layout.positions.get(node.unit.parent_id); return parent ? <path key={node.unit.id} d={`M${parent.x + 90},${parent.y + 92} V${parent.y + 116} H${node.x + 90} V${node.y}`} /> : null; })}</svg>
        {layout.nodes.map(({ unit, x, y }) => <button type="button" className={`diagram-node type-${unit.unit_type}`} dir={language === "ar" ? "rtl" : "ltr"} key={unit.id} style={{ left: x, top: y }} aria-pressed={selectedId === unit.id} onClick={() => onSelect(unit.id)}><b title={unit.name}>{unit.name}</b><small>{t(unit.unit_type.charAt(0).toUpperCase() + unit.unit_type.slice(1))} · {unit.employee_count.toLocaleString(language)}</small><small>{unit.head_name ?? t("Unassigned")}</small></button>)}
      </div></div>
    </div><p className="diagram-help">{t("Scroll to pan; select a node to inspect or edit it.")}</p>
  </section>;
}
