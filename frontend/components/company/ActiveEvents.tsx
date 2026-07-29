import { CompanyEvent } from "@/types/company";
import { formatDateTime } from "@/lib/date-utils";
import { Card, CardContent } from "@/components/ui/card";
import { Activity, Clock, CheckCircle2 } from "lucide-react";
import Link from "next/link";
import { cn } from "@/lib/utils";
import { EmptyState } from "../common/empty-state";

export function ActiveEvents({ events }: { events: CompanyEvent[] }) {
  if (events.length === 0) {
    return (
      <div className="flex flex-col gap-4">
        <h2 className="text-xl font-semibold tracking-tight">Active Events</h2>
        <Card className="border-border border-dashed bg-transparent shadow-none">
          <CardContent className="p-10">
            <EmptyState 
              icon={Activity}
              title="No active events"
              description="There are currently no monitored events actively impacting this company."
            />
          </CardContent>
        </Card>
      </div>
    );
  }

  return (
    <div className="flex flex-col gap-4">
      <h2 className="text-xl font-semibold tracking-tight flex items-center gap-2">
        Active Events
        <span className="text-xs bg-primary/10 text-primary px-2 py-0.5 rounded-full font-medium">
          {events.length}
        </span>
      </h2>
      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        {events.map((event) => {
          const isBullish = event.market_outlook?.toLowerCase() === "bullish";
          const isBearish = event.market_outlook?.toLowerCase() === "bearish";

          return (
            <Link key={event.event_id} href={`/events/${event.event_id}`}>
              <Card className="hover:bg-muted/30 transition-colors cursor-pointer border-border shadow-sm h-full group">
                <CardContent className="p-5 flex flex-col gap-4 h-full">
                  
                  {/* Top Meta */}
                  <div className="flex items-center justify-between text-xs font-medium text-muted-foreground">
                    <span className="uppercase tracking-wider">{event.source}</span>
                    <span className="flex items-center gap-1">
                      <Clock className="w-3 h-3" />
                      {event.published_at ? formatDateTime(event.published_at) : "Recently"}
                    </span>
                  </div>

                  {/* Title */}
                  <h3 className="font-semibold text-base leading-snug group-hover:text-primary transition-colors line-clamp-2">
                    {event.title}
                  </h3>
                  
                  {/* Takeaway */}
                  {event.biggest_takeaway && (
                    <p className="text-sm text-muted-foreground line-clamp-2 flex-1">
                      {event.biggest_takeaway}
                    </p>
                  )}

                  {/* Footer Stats */}
                  <div className="flex items-center gap-3 pt-2 mt-auto border-t border-border/50">
                    {event.market_outlook && (
                      <span className={cn(
                        "text-xs font-semibold px-2 py-1 rounded-sm uppercase tracking-wider",
                        isBullish ? "bg-emerald-500/10 text-emerald-500" :
                        isBearish ? "bg-red-500/10 text-red-500" :
                        "bg-blue-500/10 text-blue-500"
                      )}>
                        {event.market_outlook}
                      </span>
                    )}
                    
                    {event.confidence !== null && (
                      <div className="flex items-center gap-1.5 text-xs font-medium text-emerald-500 bg-emerald-500/10 px-2 py-1 rounded-sm ml-auto">
                        <CheckCircle2 className="w-3.5 h-3.5" />
                        <span>{Math.round(event.confidence)}% Conf</span>
                      </div>
                    )}
                  </div>
                </CardContent>
              </Card>
            </Link>
          );
        })}
      </div>
    </div>
  );
}
