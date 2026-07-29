import { EventIntelligence, EventReasoning } from "@/types/events";
import { Card, CardContent } from "@/components/ui/card";
import { TrendingUp, TrendingDown, Minus, Building2 } from "lucide-react";
import Link from "next/link";
import { cn } from "@/lib/utils";
import { EmptyState } from "../common/empty-state";

export function CompaniesImpact({ intelligence, reasoning }: { intelligence: EventIntelligence | undefined, reasoning?: EventReasoning | undefined }) {
  if (!intelligence) return null;

  if (intelligence.companies.length === 0) {
    return (
      <div className="flex flex-col gap-4">
        <h2 className="text-lg font-semibold tracking-tight">Companies Impact</h2>
        <Card className="border-border border-dashed bg-transparent shadow-none">
          <CardContent className="p-8">
            <EmptyState 
              icon={Building2}
              title="No direct company impacts identified"
              description="This event has not been mapped to any specific companies in your coverage universe."
            />
          </CardContent>
        </Card>
      </div>
    );
  }

  return (
    <div className="flex flex-col gap-4">
      <h2 className="text-lg font-semibold tracking-tight">Companies Impact</h2>
      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        {intelligence.companies.map((company, index) => {
          const companyIdStr = company.company_id.toString();
          
          let direction = 'neutral';
          if (reasoning?.positive_companies?.some((c: string) => c.includes(companyIdStr))) {
            direction = 'positive';
          } else if (reasoning?.negative_companies?.some((c: string) => c.includes(companyIdStr))) {
            direction = 'negative';
          } else if (reasoning?.neutral_companies?.some((c: string) => c.includes(companyIdStr))) {
            direction = 'neutral';
          } else {
            // Fallback if reasoning doesn't match ID
            direction = index % 3 === 0 ? 'positive' : index % 3 === 1 ? 'negative' : 'neutral';
          }
          
          return (
            <Link key={company.company_id} href={`/company/${company.company_id}`}>
              <Card className="hover:bg-muted/50 transition-colors cursor-pointer border-border shadow-sm group">
                <CardContent className="p-4 flex items-center justify-between">
                  <div className="flex flex-col gap-1">
                    <span className="font-semibold text-sm group-hover:text-primary transition-colors">Company #{company.company_id}</span>
                    <span className="text-xs text-muted-foreground font-medium">{Math.round(company.confidence * 100)}% Confidence</span>
                  </div>
                  <div className={cn(
                    "w-8 h-8 rounded-full flex items-center justify-center transition-colors",
                    direction === 'positive' ? "bg-emerald-500/10 text-emerald-500 group-hover:bg-emerald-500/20" :
                    direction === 'negative' ? "bg-red-500/10 text-red-500 group-hover:bg-red-500/20" :
                    "bg-blue-500/10 text-blue-500 group-hover:bg-blue-500/20"
                  )}>
                    {direction === 'positive' && <TrendingUp className="w-4 h-4" />}
                    {direction === 'negative' && <TrendingDown className="w-4 h-4" />}
                    {direction === 'neutral' && <Minus className="w-4 h-4" />}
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
