import { cn } from "@/lib/utils";
import Link from "next/link";
import { ChevronRight } from "lucide-react";

interface SectionHeaderProps {
  title: string;
  className?: string;
  action?: {
    label: string;
    href: string;
  };
}

export function SectionHeader({ title, className, action }: SectionHeaderProps) {
  return (
    <div className={cn("flex items-center justify-between", className)}>
      <h2 className="text-lg font-semibold tracking-tight">{title}</h2>
      {action && (
        <Link 
          href={action.href}
          className="text-sm text-muted-foreground hover:text-foreground flex items-center transition-colors"
        >
          {action.label}
          <ChevronRight className="w-4 h-4 ml-1" />
        </Link>
      )}
    </div>
  );
}
