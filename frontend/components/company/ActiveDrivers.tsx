import { DriverItem } from "@/types/company";
import { Card, CardContent } from "@/components/ui/card";
import { TrendingUp, TrendingDown, ExternalLink } from "lucide-react";
import Link from "next/link";
import { cn } from "@/lib/utils";
import { EmptyState } from "../common/empty-state";

interface ActiveDriversProps {
  positiveDrivers: DriverItem[];
  negativeDrivers: DriverItem[];
}

function DriverCard({ driver, type }: { driver: DriverItem, type: "positive" | "negative" }) {
  const Icon = type === "positive" ? TrendingUp : TrendingDown;
  const isHigh = driver.impact.toLowerCase() === "high";
  const isMedium = driver.impact.toLowerCase() === "medium";

  return (
    <Card className="border-border shadow-sm group hover:bg-muted/30 transition-colors h-full">
      <CardContent className="p-5 flex flex-col h-full gap-4">
        <div className="flex items-start justify-between gap-4">
          <div className={cn(
            "w-8 h-8 rounded-full flex items-center justify-center shrink-0",
            type === "positive" ? "bg-emerald-500/10 text-emerald-500" : "bg-red-500/10 text-red-500"
          )}>
            <Icon className="w-4 h-4" />
          </div>
          <div className={cn(
            "text-[10px] font-bold tracking-wider px-2 py-0.5 rounded-sm uppercase shrink-0",
            isHigh ? "bg-red-500/10 text-red-500" : 
            isMedium ? "bg-amber-500/10 text-amber-500" : 
            "bg-blue-500/10 text-blue-500"
          )}>
            {driver.impact} Impact
          </div>
        </div>

        <p className="text-sm font-medium flex-1">
          {driver.description}
        </p>

        {driver.source_event_id && (
          <Link href={`/events/${driver.source_event_id}`} className="text-xs text-muted-foreground hover:text-primary transition-colors flex items-center gap-1 group-hover:underline mt-2 border-t border-border/50 pt-3">
            <ExternalLink className="w-3 h-3" />
            <span className="line-clamp-1 flex-1">{driver.source_event_title || `Event #${driver.source_event_id}`}</span>
          </Link>
        )}
      </CardContent>
    </Card>
  );
}

export function ActiveDrivers({ positiveDrivers, negativeDrivers }: ActiveDriversProps) {
  if (positiveDrivers.length === 0 && negativeDrivers.length === 0) {
    return (
      <div className="flex flex-col gap-4">
        <h2 className="text-xl font-semibold tracking-tight">Active Drivers</h2>
        <Card className="border-border border-dashed bg-transparent shadow-none">
          <CardContent className="p-10">
            <EmptyState 
              icon={TrendingUp}
              title="No active drivers identified"
              description="There are currently no significant positive or negative drivers affecting this company."
            />
          </CardContent>
        </Card>
      </div>
    );
  }

  return (
    <div className="flex flex-col gap-8">
      <h2 className="text-xl font-semibold tracking-tight">Active Drivers</h2>
      
      <div className="grid grid-cols-1 md:grid-cols-2 gap-8">
        <div className="flex flex-col gap-4">
          <h3 className="text-sm font-semibold uppercase tracking-widest text-emerald-500 flex items-center gap-2">
            <TrendingUp className="w-4 h-4" /> Tailwinds
          </h3>
          {positiveDrivers.length > 0 ? (
            <div className="flex flex-col gap-4">
              {positiveDrivers.map((driver, i) => (
                <DriverCard key={i} driver={driver} type="positive" />
              ))}
            </div>
          ) : (
            <div className="text-sm text-muted-foreground p-4 bg-muted/30 rounded-lg border border-border/50">
              No positive drivers active.
            </div>
          )}
        </div>

        <div className="flex flex-col gap-4">
          <h3 className="text-sm font-semibold uppercase tracking-widest text-red-500 flex items-center gap-2">
            <TrendingDown className="w-4 h-4" /> Headwinds
          </h3>
          {negativeDrivers.length > 0 ? (
            <div className="flex flex-col gap-4">
              {negativeDrivers.map((driver, i) => (
                <DriverCard key={i} driver={driver} type="negative" />
              ))}
            </div>
          ) : (
            <div className="text-sm text-muted-foreground p-4 bg-muted/30 rounded-lg border border-border/50">
              No negative drivers active.
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
