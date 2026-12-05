"use client";

import React, { useEffect, useState } from "react";
import type { Locale } from "../../i18n/config";
import { ConsentSheet } from "../ConsentSheet/ConsentSheet";
import { buttonVariants } from "../ui/button";

export function StickyStartBar({ href, label }: { href: string; label: string }) {
  const [heroVisible, setHeroVisible] = useState(true);
  const [finalVisible, setFinalVisible] = useState(false);
  const [heroSeen, setHeroSeen] = useState(false);

  useEffect(() => {
    const hero = document.getElementById("hero-cta");
    const final = document.getElementById("final-cta");
    if (!hero || typeof IntersectionObserver === "undefined") return;
    const heroObs = new IntersectionObserver(([e]) => {
      setHeroVisible(e.isIntersecting);
      if (e.isIntersecting) setHeroSeen(true);
    });
    heroObs.observe(hero);
    const finalObs = final ? new IntersectionObserver(([e]) => setFinalVisible(e.isIntersecting)) : null;
    if (final && finalObs) finalObs.observe(final);
    return () => {
      heroObs.disconnect();
      finalObs?.disconnect();
    };
  }, []);

  const show = heroSeen && !heroVisible && !finalVisible;
  if (!show) return null;
  return (
    <div className="fixed inset-x-0 bottom-0 z-30 border-t border-line/80 bg-paper/95 px-4 pt-3 pb-[max(0.75rem,env(safe-area-inset-bottom))] shadow-float backdrop-blur-md sm:hidden">
      <a href={href} className={buttonVariants({ size: "lg", className: "w-full shadow-raised" })}>
        {label}
      </a>
    </div>
  );
}

export function SectionFocus() {
  useEffect(() => {
    function focusHeading() {
      const id = window.location.hash.slice(1);
      const heading = id ? document.getElementById(id)?.querySelector<HTMLElement>("h2") : null;
      heading?.focus({ preventScroll: true });
    }
    window.addEventListener("hashchange", focusHeading);
    return () => window.removeEventListener("hashchange", focusHeading);
  }, []);
  return null;
}

const noop = () => {};

export function ConsentPreview(props: {
  locale: Locale;
  doctor: string;
  facility: string;
  purpose: string;
  categories: string[];
}) {
  return (
    <ConsentSheet
      recipientPractitioner={props.doctor}
      recipientFacility={props.facility}
      purpose={props.purpose}
      categories={props.categories}
      locale={props.locale}
      onGrant={noop}
      onRefuse={noop}
    />
  );
}
