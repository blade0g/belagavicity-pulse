"use client";

import { useEffect, useRef, useState } from "react";
import { usePathname } from "next/navigation";
import Sidebar from "./Sidebar";
// import ChatPanel from "./ChatPanel";
import { DystopiaProvider } from "@/dystopia/DystopiaProvider";
import { LiveCamerasProvider } from "@/providers/LiveCamerasProvider";
import { RoleProvider } from "@/providers/RoleProvider";
import RoleSelectorModal from "./RoleSelectorModal";
import CinematicLayer from "./CinematicLayer";

const moduleMap: Record<string, string> = {
  "/water": "water",
  "/trust-score": "trust-score",
  "/risk-zones": "risk-zones",
  "/traffic-mood": "traffic-mood",
  "/traffic": "traffic",
  "/metabolism": "metabolism",
};

export default function DashboardShell({ children }: { children: React.ReactNode }) {
  const pathname = usePathname();
  const isPublicPage = pathname === "/" || pathname === "/landing" || pathname === "/signin";
  const module = Object.entries(moduleMap).find(([path]) => pathname.startsWith(path))?.[1] || "global";

  const mainRef = useRef<HTMLDivElement>(null);
  const contentRef = useRef<HTMLDivElement>(null);
  const [scrollY, setScrollY] = useState(0);

  // Scope the unified cinematic theme to dashboard routes only
  useEffect(() => {
    const root = document.documentElement;
    if (isPublicPage) {
      root.classList.remove("cin-app");
      return;
    }
    root.classList.add("cin-app");
    return () => root.classList.remove("cin-app");
  }, [isPublicPage]);

  useEffect(() => {
    const mainEl = mainRef.current;
    if (!mainEl) return;
    const onScroll = () => setScrollY(mainEl.scrollTop);
    mainEl.addEventListener("scroll", onScroll, { passive: true });
    return () => mainEl.removeEventListener("scroll", onScroll);
  }, []);

  if (isPublicPage) {
    return (
      <div className="min-h-screen w-full relative overflow-x-hidden">
        <div
          className="ambient-particles-bg"
          style={{ transform: `translateY(${-scrollY * 0.12}px)` }}
        />
        <main ref={mainRef} className="w-full min-h-screen z-10 relative">
          {children}
        </main>
      </div>
    );
  }

  return (
    <LiveCamerasProvider enabled={!isPublicPage}>
      <RoleProvider>
        <DystopiaProvider>
          <div className="flex h-screen overflow-hidden relative">
            <div
              className="ambient-particles-bg"
              style={{ transform: `translateY(${-scrollY * 0.12}px)` }}
            />
            <Sidebar />
            <main ref={mainRef} className="flex-1 overflow-y-auto z-10 relative">
              <div ref={contentRef}>{children}</div>
            </main>
            <CinematicLayer wrapper={mainRef} content={contentRef} />
            {/* <ChatPanel module={module} /> */}
          </div>
          <RoleSelectorModal />
        </DystopiaProvider>
      </RoleProvider>
    </LiveCamerasProvider>
  );
}
