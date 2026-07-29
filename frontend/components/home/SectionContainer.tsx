"use client";

import { motion } from "framer-motion";
import { cn } from "@/lib/utils";

interface SectionContainerProps {
  children: React.ReactNode;
  className?: string;
  delay?: number;
}

export function SectionContainer({ children, className, delay = 0 }: SectionContainerProps) {
  return (
    <motion.section
      initial={{ opacity: 0, y: 10 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.4, ease: "easeOut", delay }}
      className={cn("flex flex-col gap-4", className)}
    >
      {children}
    </motion.section>
  );
}
