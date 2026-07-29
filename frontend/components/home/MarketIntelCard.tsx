import { MarketIntelEvent } from "@/types/home";
import { Card, CardContent } from "@/components/ui/card";
import Link from "next/link";
import { Globe } from "lucide-react";
import { EmptyState } from "./EmptyState";

interface MarketIntelSectionProps {
  events: MarketIntelEvent[];
}

export function MarketIntelSection({ events }: MarketIntelSectionProps) {
  if (!events || events.length === 0) {
    return <EmptyState title="No intelligence updates" />;
  }

  // Display only top 2-3 events as requested
  const topEvents = events.slice(0, 3);

  return (
    <div className="flex flex-col gap-3">
      {topEvents.map(event => (
        <Link key={event.id} href={event.href} className="group block">
          <Card className="border-border transition-colors hover:border-foreground/20 hover:bg-muted/10 shadow-none">
            <CardContent className="p-4 flex gap-3">
              <div className="mt-0.5 text-muted-foreground group-hover:text-primary transition-colors">
                <Globe className="w-4 h-4" />
              </div>
              <div className="flex flex-col gap-1">
                <h4 className="text-sm font-medium leading-snug group-hover:text-foreground transition-colors">
                  {event.title}
                </h4>
                <p className="text-xs text-muted-foreground line-clamp-2 leading-relaxed">
                  {event.summary}
                </p>
              </div>
            </CardContent>
          </Card>
        </Link>
      ))}
    </div>
  );
}

export function MarketIntelSkeleton() {
  return (
    <div className="flex flex-col gap-3">
      {[1, 2].map(i => (
        <Card key={i} className="border-border shadow-none">
          <CardContent className="p-4 flex gap-3">
            <div className="mt-0.5 w-4 h-4 rounded-full bg-muted animate-pulse shrink-0" />
            <div className="flex flex-col gap-2 w-full">
              <div className="h-4 w-3/4 bg-muted animate-pulse rounded" />
              <div className="h-3 w-full bg-muted animate-pulse rounded" />
              <div className="h-3 w-5/6 bg-muted animate-pulse rounded" />
            </div>
          </CardContent>
        </Card>
      ))}
    </div>
  );
}
