import { EventIntelligence, EventReasoning } from "@/types/events";
import { Card, CardContent } from "@/components/ui/card";
import { Clock, Target, Loader2, Minus, LayoutGrid, Users } from "lucide-react";
import { EmptyState } from "../common/empty-state";
import { cn } from "@/lib/utils";

interface MarketSnapshotProps {
  intelligence: EventIntelligence | undefined;
  reasoning: EventReasoning | undefined;
}

export function MarketSnapshot({ intelligence, reasoning }: MarketSnapshotProps) {
  if (!intelligence || !reasoning) {
    return (
      <Card className="border-border bg-card/50 overflow-hidden relative shadow-sm">
        <CardContent className="p-8">
          <EmptyState 
            icon={Target} 
            title="Intelligence Report Generating" 
            description="Our AI is currently analyzing this event. The market snapshot will be available shortly." 
          />
        </CardContent>
      </Card>
    );
  }

  // The frontend should NOT infer business logic (e.g. Bullish vs Bearish based on counts).
  // We check for an explicit backend field. Since the backend does not provide it yet, we show an awaiting state.
  const payload = reasoning.payload as Record<string, string> | null;
  const explicitOutlook = payload?.market_outlook; 
  
  const outlook = explicitOutlook || "Awaiting Intelligence";
  const isAwaiting = !explicitOutlook;
  
  const outlookColor = isAwaiting ? "text-amber-500" : "text-blue-500"; // Generic fallback if explicit exists
  const OutlookIcon = isAwaiting ? Loader2 : Minus;

  // Fallbacks for missing backend data
  const timeHorizon = payload?.time_horizon || "Pending Analysis"; 
  const validationStatus = "Being Validated"; // Backend missing explicit status

  return (
    <Card className="border-border bg-card shadow-md overflow-hidden relative">
      <div className="absolute top-0 left-0 w-1 h-full bg-foreground" />
      <CardContent className="p-6 md:p-8">
        <div className="grid grid-cols-1 md:grid-cols-12 gap-8 md:gap-12">
          
          {/* Outlook (Left) */}
          <div className="md:col-span-5 flex flex-col justify-center gap-6 border-b md:border-b-0 md:border-r border-border pb-8 md:pb-0 md:pr-8">
            <div className="flex flex-col gap-1">
              <h3 className="text-xs font-semibold text-muted-foreground tracking-wider uppercase">
                Expected Market Outlook
              </h3>
              <div className={cn("flex items-center gap-3 mt-2", outlookColor)}>
                <OutlookIcon className={cn("w-8 h-8", isAwaiting && "animate-spin")} />
                <span className={cn("text-3xl font-bold tracking-tight", isAwaiting && "text-xl text-muted-foreground font-medium")}>
                  {outlook}
                </span>
              </div>
            </div>

            <div className="grid grid-cols-2 gap-4">
              <div className="flex flex-col gap-1">
                <span className="text-[10px] uppercase tracking-wider text-muted-foreground font-semibold">Time Horizon</span>
                <div className="flex items-center gap-1.5 text-sm font-medium">
                  <Clock className="w-3.5 h-3.5 opacity-70" />
                  <span className={cn(!explicitOutlook && "text-muted-foreground italic")}>{timeHorizon}</span>
                </div>
              </div>
              <div className="flex flex-col gap-1">
                <span className="text-[10px] uppercase tracking-wider text-muted-foreground font-semibold">Validation</span>
                <span className="text-sm font-medium text-amber-500">{validationStatus}</span>
              </div>
            </div>
          </div>

          {/* Details (Right) */}
          <div className="md:col-span-7 grid grid-cols-1 sm:grid-cols-2 gap-8">
            
            <div className="flex flex-col gap-5">
              <div className="flex flex-col gap-2 h-full">
                <h3 className="text-[10px] font-semibold text-foreground tracking-wider uppercase flex items-center gap-1.5 mb-2">
                  Primary Winners & Losers
                </h3>
                
                {intelligence.companies.length > 0 ? (
                  <div className="flex flex-wrap gap-2">
                    {intelligence.companies.slice(0, 4).map((c, i) => (
                      <span key={i} className="text-sm font-medium bg-secondary text-secondary-foreground px-2.5 py-1 rounded-sm">
                        Company #{c.company_id}
                      </span>
                    ))}
                  </div>
                ) : (
                  <div className="h-full flex items-center bg-muted/30 rounded-lg border border-dashed border-border p-4">
                    <EmptyState 
                      icon={Users} 
                      title="No companies mapped" 
                      description="Awaiting explicit sector and company impact mapping." 
                      className="p-0 text-left items-start [&>div]:mb-2 [&>h3]:text-sm [&>p]:text-xs [&>p]:max-w-[200px]"
                    />
                  </div>
                )}
              </div>
            </div>

            <div className="flex flex-col gap-2 h-full">
              <h3 className="text-[10px] font-semibold text-foreground tracking-wider uppercase mb-2">
                Affected Sectors
              </h3>
              
              {intelligence.sectors.length > 0 ? (
                <div className="flex flex-wrap gap-2">
                  {intelligence.sectors.map((s, i) => (
                    <span key={i} className="text-xs font-medium border border-border px-2 py-1 rounded-sm bg-card">
                      Sector #{s.sector_id}
                    </span>
                  ))}
                </div>
              ) : (
                <div className="h-full flex items-center bg-muted/30 rounded-lg border border-dashed border-border p-4">
                  <EmptyState 
                    icon={LayoutGrid} 
                    title="No sectors identified" 
                    description="Analysis pending for sector-level impacts." 
                    className="p-0 text-left items-start [&>div]:mb-2 [&>h3]:text-sm [&>p]:text-xs [&>p]:max-w-[200px]"
                  />
                </div>
              )}
            </div>

          </div>
        </div>
      </CardContent>
    </Card>
  );
}
