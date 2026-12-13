"use client";
import { useEffect, useRef, useState } from "react";
import Link from "next/link";
import dynamic from "next/dynamic";
import gsap from "gsap";
import { ScrollTrigger } from "gsap/ScrollTrigger";
import Lenis from "lenis";
import "./cinematic.css";

const CityShader = dynamic(() => import("./CityShader"), { ssr: false });

const MODULES = [
  { n: "01", t: "Water", d: "Fairness-scored daily supply for 58 wards, tanker dispatch and leakage detection.", href: "/water" },
  { n: "02", t: "Traffic", d: "Nine linked junctions, vision-based vehicle counts and an ambulance green corridor.", href: "/traffic-management" },
  { n: "03", t: "Risk", d: "Accident-prone segments and six reported black spots, flagged before crashes occur.", href: "/risk-zones" },
  { n: "04", t: "Metabolism", d: "Stress-test floods, heat and festivals and watch the cascade across every system.", href: "/metabolism" },
  { n: "05", t: "Health", d: "Ward-level early warning from stagnant water, heat and complaint density.", href: "/health-watch" },
  { n: "06", t: "Civic Agent", d: "Ask in plain language. Every answer is backed by a real tool call.", href: "/agent" },
];
const STATS: [number, string][] = [[58, "Wards monitored"], [9, "Linked junctions"], [6, "Reported black spots"], [5, "Stress scenarios"]];
const MANIFESTO = "A city is not a collection of departments. It is one organism. Belagavi CityPulse reads its water, roads, air and health as a single living system, so decisions are made before the crisis arrives.";

const Chars = ({ text }: { text: string }) => (
  <>{text.split("").map((c, i) => <span key={i} className="cp-ch">{c === " " ? "\u00A0" : c}</span>)}</>
);

export default function Landing() {
  const root = useRef<HTMLDivElement>(null);
  const [pct, setPct] = useState(0);
  const [ready, setReady] = useState(false);

  useEffect(() => {
    const o = { v: 0 };
    const tw = gsap.to(o, { v: 100, duration: 2.2, ease: "power2.inOut", onUpdate: () => setPct(Math.round(o.v)), onComplete: () => setReady(true) });
    return () => { tw.kill(); };
  }, []);

  useEffect(() => {
    if (!ready || !root.current) return;
    gsap.registerPlugin(ScrollTrigger);
    const lenis = new Lenis({ lerp: 0.09 });
    lenis.on("scroll", ScrollTrigger.update);
    const tick = (t: number) => lenis.raf(t * 1000);
    gsap.ticker.add(tick); gsap.ticker.lagSmoothing(0);
    const el = root.current;
    const ctx = gsap.context(() => {
      gsap.to(".cp-loader", { yPercent: -100, duration: 1.1, ease: "power4.inOut" });
      gsap.from(".cp-title .cp-ch", { yPercent: 110, rotateX: -70, opacity: 0, filter: "blur(12px)", stagger: 0.05, duration: 1.2, ease: "power4.out", delay: 0.5 });
      gsap.from(".cp-fade", { y: 30, opacity: 0, stagger: 0.12, duration: 1, delay: 1.1, ease: "power3.out" });
      gsap.fromTo(".cp-word", { opacity: 0.12 }, { opacity: 1, stagger: 0.05, ease: "none", scrollTrigger: { trigger: ".cp-manifesto", start: "top 70%", end: "bottom 60%", scrub: true } });
      gsap.utils.toArray<HTMLElement>(".cp-num").forEach((n) => {
        const o = { v: 0 };
        gsap.to(o, { v: Number(n.dataset.to), duration: 1.8, ease: "power2.out", scrollTrigger: { trigger: n, start: "top 88%" }, onUpdate: () => { n.textContent = String(Math.round(o.v)); } });
      });
      const track = el.querySelector<HTMLElement>(".cp-track")!;
      const dist = () => Math.max(0, track.scrollWidth - window.innerWidth);
      gsap.to(track, { x: () => -dist(), ease: "none", scrollTrigger: { trigger: ".cp-h", start: "top top", end: () => "+=" + dist(), pin: true, scrub: 1, invalidateOnRefresh: true } });
      gsap.from(".cp-cta .cp-ch", { yPercent: 100, opacity: 0, stagger: 0.03, duration: 1, ease: "power4.out", scrollTrigger: { trigger: ".cp-cta", start: "top 75%" } });
    }, el);

    let off = () => {};
    if (window.matchMedia("(pointer: fine)").matches) {
      const dot = el.querySelector<HTMLElement>(".cp-cur")!;
      const xTo = gsap.quickTo(dot, "x", { duration: 0.35, ease: "power3" });
      const yTo = gsap.quickTo(dot, "y", { duration: 0.35, ease: "power3" });
      const move = (e: MouseEvent) => { xTo(e.clientX); yTo(e.clientY); };
      const over = (e: MouseEvent) => {
        const t = (e.target as HTMLElement).closest<HTMLElement>("[data-cursor]");
        dot.classList.toggle("on", !!t); dot.dataset.label = t?.dataset.cursor || "";
      };
      window.addEventListener("mousemove", move); window.addEventListener("mouseover", over);
      const cleanups = Array.from(el.querySelectorAll<HTMLElement>("[data-mag]")).map((b) => {
        const mv = (e: MouseEvent) => { const r = b.getBoundingClientRect(); gsap.to(b, { x: (e.clientX - r.left - r.width / 2) * 0.3, y: (e.clientY - r.top - r.height / 2) * 0.3, duration: 0.4 }); };
        const lv = () => gsap.to(b, { x: 0, y: 0, duration: 0.7, ease: "elastic.out(1,0.4)" });
        b.addEventListener("mousemove", mv); b.addEventListener("mouseleave", lv);
        return () => { b.removeEventListener("mousemove", mv); b.removeEventListener("mouseleave", lv); };
      });
      off = () => { window.removeEventListener("mousemove", move); window.removeEventListener("mouseover", over); cleanups.forEach((f) => f()); };
    }
    return () => { off(); ctx.revert(); gsap.ticker.remove(tick); lenis.destroy(); ScrollTrigger.getAll().forEach((s) => s.kill()); };
  }, [ready]);

  return (
    <div className="cp" ref={root}>
      <div className="cp-loader"><span>BELAGAVI CITYPULSE — INITIALISING CITY INTELLIGENCE</span><b>{String(pct).padStart(2, "0")}%</b></div>
      <div className="cp-cur" data-label="" />
      <div className="cp-grain" />
      <div className="cp-gl"><CityShader /></div>

      <header className="cp-nav">
        <span>◉ CityPulse</span>
        <nav>{MODULES.slice(0, 5).map((m) => <Link key={m.t} href={m.href} data-cursor="Open">{m.t}</Link>)}</nav>
        <Link href="/agent" data-cursor="Go">Civic Agent →</Link>
      </header>

      <section className="cp-hero">
        <div className="cp-live cp-fade"><i />CITY ONLINE · BELAGAVI · 58 WARDS · 9 JUNCTIONS</div>
        <h1 className="cp-title" aria-label="CITYPULSE"><Chars text="CITYPULSE" /></h1>
        <div className="cp-row cp-fade">
          <p>An intelligent operating system for Belagavi: water, traffic, risk, health and resilience in one living view.</p>
          <Link href="/agent" className="cp-btn" data-mag data-cursor="Enter">Explore City <span>→</span></Link>
        </div>
      </section>

      <section className="cp-manifesto">
        {MANIFESTO.split(" ").map((w, i) => <span key={i} className="cp-word">{w} </span>)}
      </section>

      <section className="cp-stats">
        {STATS.map(([n, l]) => <div key={l}><b className="cp-num" data-to={n}>0</b><span>{l}</span></div>)}
      </section>

      <section className="cp-h">
        <div className="cp-track">
          <div className="cp-intro"><small>Six systems</small>One city,<br />read as one.</div>
          {MODULES.map((m) => (
            <Link key={m.t} href={m.href} className="cp-card" data-cursor="Open">
              <em>{m.n}</em>
              <div><h3>{m.t}</h3><p>{m.d}</p><span>Open module →</span></div>
            </Link>
          ))}
        </div>
      </section>

      <section className="cp-cta">
        <h2><Chars text="ENTER" /><br /><Chars text="THE CITY" /></h2>
        <Link href="/agent" className="cp-btn" data-mag data-cursor="Enter">Launch CityPulse <span>→</span></Link>
      </section>
      <footer className="cp-foot"><span>Belagavi CityPulse</span><span>Powered by Gemma · FastAPI · Next.js</span></footer>
    </div>
  );
}
