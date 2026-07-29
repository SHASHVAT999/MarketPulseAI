import { MarketSnapshot } from "@/types/home";
import { Card, CardContent } from "@/components/ui/card";
import { Sunrise, Moon } from "lucide-react";
import { EmptyState } from "./EmptyState";

interface MarketSnapshotCardProps {
  snapshot: MarketSnapshot | null;
}

export function MarketSnapshotCard({ snapshot }: MarketSnapshotCardProps) {
  if (!snapshot || (snapshot.overnight.length === 0 && snapshot.today.length === 0)) {
    return <EmptyState title="No snapshot available" />;
  }

  return (
    <Card className="bg-card shadow-sm border-border">
      <CardContent className="p-5 sm:p-6 grid grid-cols-1 sm:grid-cols-2 gap-8 divide-y sm:divide-y-0 sm:divide-x divide-border">
        
        {/* Overnight Section */}
        <div className="flex flex-col gap-4 sm:pr-4">
          <div className="flex items-center gap-2 text-muted-foreground">
            <Moon className="w-4 h-4" />
            <h3 className="font-medium text-sm tracking-wide uppercase">Overnight</h3>
          </div>
          <ul className="space-y-3">
            {snapshot.overnight.map((item, idx) => (
              <li key={idx} className="flex items-start gap-2.5">
                <span className="w-1.5 h-1.5 rounded-full bg-foreground/20 mt-2 shrink-0" />
                <span className="text-sm text-foreground/90 font-medium leading-relaxed">{item}</span>
              </li>
            ))}
          </ul>
        </div>

        {/* Today Section */}
        <div className="flex flex-col gap-4 pt-6 sm:pt-0 sm:pl-4">
          <div className="flex items-center gap-2 text-muted-foreground">
            <Sunrise className="w-4 h-4" />
            <h3 className="font-medium text-sm tracking-wide uppercase">Today&apos;s key events</h3>
          </div>
          <ul className="space-y-3">
            {snapshot.today.map((item, idx) => (
              <li key={idx} className="flex items-start gap-2.5">
                <span className="w-1.5 h-1.5 rounded-full bg-foreground/20 mt-2 shrink-0" />
                <span className="text-sm text-foreground/90 font-medium leading-relaxed">{item}</span>
              </li>
            ))}
          </ul>
        </div>

      </CardContent>
    </Card>
  );
}

export function MarketSnapshotSkeleton() {
  return (
    <Card>
      <CardContent className="p-5 sm:p-6 grid grid-cols-1 sm:grid-cols-2 gap-8 divide-y sm:divide-y-0 sm:divide-x divide-border">
        <div className="flex flex-col gap-4">
          <div className="h-5 w-24 bg-muted animate-pulse rounded" />
          <div className="space-y-4">
            {[1, 2, 3].map(i => (
              <div key={i} className="flex gap-2">
                <div className="w-1.5 h-1.5 rounded-full bg-muted mt-1.5 shrink-0" />
                <div className="h-4 w-3/4 bg-muted animate-pulse rounded" />
              </div>
            ))}
          </div>
        </div>
        <div className="flex flex-col gap-4 pt-6 sm:pt-0 sm:pl-4">
          <div className="h-5 w-32 bg-muted animate-pulse rounded" />
          <div className="space-y-4">
            {[1, 2, 3].map(i => (
              <div key={i} className="flex gap-2">
                <div className="w-1.5 h-1.5 rounded-full bg-muted mt-1.5 shrink-0" />
                <div className="h-4 w-3/4 bg-muted animate-pulse rounded" />
              </div>
            ))}
          </div>
        </div>
      </CardContent>
    </Card>
  );
}
