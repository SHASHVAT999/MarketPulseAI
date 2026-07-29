import { AttentionEvent } from "@/types/home";
import { Card, CardContent } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import Link from "next/link";
import { Clock, ShieldAlert } from "lucide-react";
import { cn } from "@/lib/utils";

interface AttentionCardProps {
  event: AttentionEvent;
}

export function AttentionCard({ event }: AttentionCardProps) {
  const isHighPriority = event.priority === "HIGH";

  return (
    <Link href={event.href} className="block group">
      <Card className={cn(
        "transition-all hover:border-foreground/30 hover:shadow-md",
        isHighPriority ? "border-destructive/30" : "border-border"
      )}>
        <CardContent className="p-4 sm:p-5 flex flex-col gap-3">
          <div className="flex items-start justify-between gap-4">
            <h3 className="font-medium text-base leading-snug group-hover:text-primary transition-colors line-clamp-2">
              {event.title}
            </h3>
            <Badge 
              variant={isHighPriority ? "destructive" : "secondary"}
              className={cn("shrink-0 text-[10px] px-1.5 py-0 uppercase font-semibold tracking-wider h-5")}
            >
              {event.priority}
            </Badge>
          </div>

          <div className="flex flex-wrap items-center gap-x-4 gap-y-2 mt-1">
            <div className="flex items-center gap-1.5 text-xs text-muted-foreground">
              <ShieldAlert className="w-3.5 h-3.5" />
              <span>Confidence {event.confidenceScore}%</span>
            </div>
            
            <div className="flex items-center gap-1.5 text-xs text-muted-foreground">
              <Clock className="w-3.5 h-3.5" />
              <span>{event.publishedAt}</span>
            </div>
          </div>

          <div className="flex flex-wrap gap-1.5 pt-2 border-t mt-1">
            {event.affectedCompanies.map(company => (
              <span 
                key={company} 
                className="inline-flex items-center rounded-md bg-secondary px-2 py-0.5 text-xs font-medium text-secondary-foreground"
              >
                {company}
              </span>
            ))}
          </div>
        </CardContent>
      </Card>
    </Link>
  );
}

export function AttentionCardSkeleton() {
  return (
    <Card>
      <CardContent className="p-4 sm:p-5 flex flex-col gap-4">
        <div className="flex justify-between gap-4">
          <div className="space-y-2 w-full">
            <div className="h-5 w-3/4 bg-muted animate-pulse rounded" />
            <div className="h-5 w-1/2 bg-muted animate-pulse rounded" />
          </div>
          <div className="h-5 w-12 bg-muted animate-pulse rounded shrink-0" />
        </div>
        <div className="flex gap-4">
          <div className="h-4 w-24 bg-muted animate-pulse rounded" />
          <div className="h-4 w-24 bg-muted animate-pulse rounded" />
        </div>
        <div className="flex gap-2 pt-3 border-t">
          <div className="h-5 w-16 bg-muted animate-pulse rounded-md" />
          <div className="h-5 w-16 bg-muted animate-pulse rounded-md" />
        </div>
      </CardContent>
    </Card>
  );
}
