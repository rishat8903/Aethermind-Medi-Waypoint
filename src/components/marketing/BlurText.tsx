"use client";

import React, { useEffect, useState } from "react";
import { motion, useReducedMotion } from "motion/react";
import { cn } from "../../lib/cn";

export interface BlurTextProps {
  text: string;
  className?: string;
  delay?: number;
}

export function BlurText({ text, className, delay = 0.08 }: BlurTextProps) {
  const [mounted, setMounted] = useState(false);
  useEffect(() => setMounted(true), []);
  const prefersReduced = useReducedMotion();
  const words = text.split(" ");

  if (!mounted || prefersReduced) {
    return <span className={className}>{text}</span>;
  }

  return (
    <span className={cn("inline-block", className)}>
      {words.map((word, index) => (
        <motion.span
          key={`${word}-${index}`}
          initial={false}
          animate={{ opacity: 1, y: 0 }}
          transition={{
            duration: 0.24,
            delay: index * delay,
            ease: [0.25, 0.1, 0.25, 1],
          }}
          className="inline-block whitespace-pre"
        >
          {word}{index < words.length - 1 ? " " : ""}
        </motion.span>
      ))}
    </span>
  );
}
