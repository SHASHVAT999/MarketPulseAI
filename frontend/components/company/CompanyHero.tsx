import { CompanyResponse } from "@/types/company";
import { formatDateTime } from "@/lib/date-utils";
import { Building2, Globe, Hash } from "lucide-react";

interface CompanyHeroProps {
  company: CompanyResponse;
  latestUpdate: string | null;
}

export function CompanyHero({ company, latestUpdate }: CompanyHeroProps) {
  return (
    <div className="border-b border-border bg-card/30">
      <div className="max-w-4xl mx-auto px-4 sm:px-8 py-8 md:py-12 flex flex-col gap-4">
        {/* Top Badges */}
        <div className="flex flex-wrap items-center gap-3">
          {company.exchange && (
            <span className="text-[10px] font-bold tracking-wider px-2 py-0.5 rounded-sm uppercase bg-primary/10 text-primary">
              {company.exchange}
            </span>
          )}
          <span className="text-xs text-muted-foreground font-medium flex items-center gap-1">
            <Hash className="w-3.5 h-3.5" />
            {company.ticker}
          </span>
          {company.country && (
            <span className="text-xs text-muted-foreground font-medium flex items-center gap-1">
              <Globe className="w-3.5 h-3.5" />
              {company.country}
            </span>
          )}
        </div>

        {/* Title */}
        <h1 className="text-3xl md:text-5xl font-semibold tracking-tight text-foreground leading-tight md:leading-[1.1]">
          {company.name}
        </h1>

        {/* Footer info */}
        <div className="flex items-center gap-4 mt-2">
          {company.sector_id && (
            <div className="flex items-center gap-1.5 text-xs font-medium px-2.5 py-1 rounded-sm border bg-muted/50 text-muted-foreground border-border">
              <Building2 className="w-3.5 h-3.5" />
              <span>Sector ID: {company.sector_id}</span>
            </div>
          )}
          
          <div className="text-xs font-medium text-muted-foreground px-2.5 py-1">
            {latestUpdate ? `Last updated: ${formatDateTime(latestUpdate)}` : "No recent events"}
          </div>
        </div>
      </div>
    </div>
  );
}
