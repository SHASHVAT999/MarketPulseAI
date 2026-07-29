import { FollowedCompany, CompanyStatusGroup } from "@/types/home";
import Link from "next/link";
import { cn } from "@/lib/utils";
import { EmptyState } from "./EmptyState";
import { AlertCircle, Activity, Minus } from "lucide-react";

interface MyMarketSectionProps {
  companies: FollowedCompany[];
}

const statusOrder: CompanyStatusGroup[] = ["Needs Attention", "Recent Updates", "No Major Changes"];

const statusConfig: Record<CompanyStatusGroup, { icon: React.ReactNode, color: string }> = {
  "Needs Attention": { icon: <AlertCircle className="w-4 h-4" />, color: "text-destructive" },
  "Recent Updates": { icon: <Activity className="w-4 h-4" />, color: "text-primary" },
  "No Major Changes": { icon: <Minus className="w-4 h-4" />, color: "text-muted-foreground" },
};

export function MyMarketSection({ companies }: MyMarketSectionProps) {
  if (!companies || companies.length === 0) {
    return <EmptyState title="No companies followed" description="Start following companies to see them here." />;
  }

  // Group companies by status
  const grouped = companies.reduce((acc, company) => {
    if (!acc[company.statusGroup]) acc[company.statusGroup] = [];
    acc[company.statusGroup].push(company);
    return acc;
  }, {} as Record<CompanyStatusGroup, FollowedCompany[]>);

  return (
    <div className="flex flex-col gap-6">
      {statusOrder.map(status => {
        const groupCompanies = grouped[status];
        if (!groupCompanies || groupCompanies.length === 0) return null;

        return (
          <div key={status} className="flex flex-col gap-3">
            <div className="flex items-center gap-2">
              <div className={cn("shrink-0", statusConfig[status].color)}>
                {statusConfig[status].icon}
              </div>
              <h4 className="text-sm font-medium tracking-tight text-muted-foreground">
                {status}
              </h4>
            </div>
            
            <div className="grid grid-cols-2 sm:grid-cols-3 gap-3">
              {groupCompanies.map(company => (
                <Link key={company.id} href={company.href} className="group block">
                  <div className="px-3 py-2.5 rounded-lg border border-border bg-card transition-colors hover:border-foreground/20 hover:bg-muted/30">
                    <div className="text-sm font-medium group-hover:text-foreground transition-colors truncate">
                      {company.name}
                    </div>
                    <div className="text-xs text-muted-foreground mt-0.5">
                      {company.ticker}
                    </div>
                  </div>
                </Link>
              ))}
            </div>
            {/* Divider between sections, except last one */}
            {status !== "No Major Changes" && <div className="border-b border-border mt-3" />}
          </div>
        );
      })}
    </div>
  );
}

export function MyMarketSkeleton() {
  return (
    <div className="flex flex-col gap-6">
      {[1, 2].map((group) => (
        <div key={group} className="flex flex-col gap-3">
          <div className="flex items-center gap-2">
            <div className="w-4 h-4 rounded-full bg-muted animate-pulse" />
            <div className="h-4 w-28 bg-muted animate-pulse rounded" />
          </div>
          <div className="grid grid-cols-2 sm:grid-cols-3 gap-3">
            {[1, 2, 3].map((card) => (
              <div key={card} className="px-3 py-2.5 rounded-lg border border-border bg-card h-[60px] animate-pulse" />
            ))}
          </div>
          {group === 1 && <div className="border-b border-border mt-3" />}
        </div>
      ))}
    </div>
  );
}
