"use client";

import { useEffect, useRef, type RefObject } from "react";
import { usePathname } from "next/navigation";
import Lenis from "lenis";
import gsap from "gsap";

const REVEAL_SELECTOR =
  ".page-panel, .glass-panel, .stat-card-glass, .stat-card-3d, .stat-subcard, .card";
const SCROLL_PREVENT_SELECTOR =
  ".leaflet-container, .mapboxgl-map, [data-lenis-prevent], canvas, input, textarea, select";
const CURSOR_TARGET_SELECTOR =
  "a, button, [role='button'], .glass-panel, .page-panel, .stat-card-glass, .nav-item";

interface Props {
  wrapper: RefObject<HTMLElement | null>;
  content: RefObject<HTMLElement | null>;
}

/**
 * Brings the landing page's motion language to every dashboard route:
 * smooth inertial scrolling, a film-grain overlay, a lime cursor follower,
 * and staggered reveals of cards on each page change.
 * Mounted only on non-public routes, so the landing page is unaffected.
 */
export default function CinematicLayer({ wrapper, content }: Props) {
  const pathname = usePathname();
  const cursorRef = useRef<HTMLDivElement>(null);
  const reduceMotion = useRef(false);

  // Smooth scroll on the main scroll container (Lenis)
  useEffect(() => {
    const w = wrapper.current;
    const c = content.current;
    if (!w || !c) return;
    reduceMotion.current = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    if (reduceMotion.current) return;

    const lenis = new Lenis({
      wrapper: w,
      content: c,
      lerp: 0.09,
      smoothWheel: true,
      prevent: (node) => !!node.closest(SCROLL_PREVENT_SELECTOR),
    });

    let frame = 0;
    const raf = (t: number) => {
      lenis.raf(t);
      frame = requestAnimationFrame(raf);
    };
    frame = requestAnimationFrame(raf);

    return () => {
      cancelAnimationFrame(frame);
      lenis.destroy();
    };
  }, [wrapper, content]);

  // Lime cursor follower (fine pointers only)
  useEffect(() => {
    const dot = cursorRef.current;
    if (!dot || !window.matchMedia("(pointer: fine)").matches) return;

    const xTo = gsap.quickTo(dot, "x", { duration: 0.35, ease: "power3" });
    const yTo = gsap.quickTo(dot, "y", { duration: 0.35, ease: "power3" });
    const move = (e: MouseEvent) => {
      xTo(e.clientX);
      yTo(e.clientY);
    };
    const over = (e: MouseEvent) => {
      const hit = (e.target as HTMLElement | null)?.closest(CURSOR_TARGET_SELECTOR);
      dot.classList.toggle("on", !!hit);
    };

    window.addEventListener("mousemove", move);
    window.addEventListener("mouseover", over);
    return () => {
      window.removeEventListener("mousemove", move);
      window.removeEventListener("mouseover", over);
    };
  }, []);

  // Staggered card reveal on each route change
  useEffect(() => {
    const c = content.current;
    if (!c) return;

    const page = gsap.fromTo(
      c.firstElementChild ?? c,
      { opacity: 0, y: 12 },
      { opacity: 1, y: 0, duration: 0.6, ease: "power3.out", clearProps: "opacity,transform" }
    );

    const cards = c.querySelectorAll<HTMLElement>(REVEAL_SELECTOR);
    const cardTween =
      cards.length > 0
        ? gsap.fromTo(
            cards,
            { y: 22, opacity: 0 },
            {
              y: 0,
              opacity: 1,
              duration: 0.7,
              ease: "power3.out",
              stagger: 0.04,
              clearProps: "transform,opacity",
            }
          )
        : null;

    return () => {
      page.kill();
      cardTween?.kill();
    };
  }, [pathname, content]);

  return (
    <>
      <div className="cin-grain" aria-hidden="true" />
      <div ref={cursorRef} className="cin-cursor" aria-hidden="true" />
    </>
  );
}
