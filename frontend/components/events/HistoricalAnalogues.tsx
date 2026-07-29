import { EventReasoning } from "@/types/events";
import { Card, CardContent } from "@/components/ui/card";
import { History } from "lucide-react";

export function HistoricalAnalogues({ reasoning }: { reasoning: EventReasoning | undefined }) {
  if (!reasoning?.historical_analogues || reasoning.historical_analogues.length === 0) return null;

  return (
    <div className="flex flex-col gap-4">
      <div className="flex items-center gap-2">
        <History className="w-5 h-5 text-muted-foreground" />
        <h2 className="text-lg font-semibold tracking-tight">Historical Analogues</h2>
      </div>
      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        {reasoning.historical_analogues.map((analogue, idx) => (
          <Card key={idx} className="border-border shadow-sm bg-card/50">
            <CardContent className="p-5 flex flex-col gap-3">
              <div className="flex justify-between items-start gap-2">
                <span className="font-medium text-sm text-foreground">
                  {analogue.event || "Similar historical event"}
                </span>
                {analogue.similarity && (
                  <span className="text-[10px] font-semibold bg-secondary text-secondary-foreground px-2 py-0.5 rounded-sm whitespace-nowrap">
                    {analogue.similarity} Match
                  </span>
                )}
              </div>
              <div className="flex flex-col gap-1 text-xs">
                {analogue.date && (
                  <span className="text-muted-foreground">{analogue.date}</span>
                )}
                {analogue.outcome && (
                  <span className="text-foreground mt-1 line-clamp-2">{analogue.outcome}</span>
                )}
              </div>
            </CardContent>
          </Card>
        ))}
      </div>
    </div>
  );
}
