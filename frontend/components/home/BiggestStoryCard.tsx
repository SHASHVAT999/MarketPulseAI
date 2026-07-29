import { AttentionEvent } from "@/types/home";
import { Card, CardContent } from "@/components/ui/card";
import Link from "next/link";
import { ArrowRight, Building2 } from "lucide-react";
import { cn } from "@/lib/utils";

interface BiggestStoryCardProps {
  story: AttentionEvent;
}

export function BiggestStoryCard({ story }: BiggestStoryCardProps) {
  if (!story) return null;

  return (
    <Link href={story.href} className="block group outline-none focus-visible:ring-2 focus-visible:ring-ring focus-visible:ring-offset-2 rounded-xl">
      <Card className="border-border bg-card/50 backdrop-blur-sm overflow-hidden relative shadow-sm transition-all duration-300 hover:shadow-md hover:border-foreground/30 hover:bg-card">
        <CardContent className="p-6 md:p-8 flex flex-col gap-6">
          {/* Header Metadata */}
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-3">
              <span className={cn(
                "text-[10px] font-bold tracking-wider px-2 py-0.5 rounded-sm uppercase",
                story.priority === 'HIGH' ? 'bg-red-500/10 text-red-500' :
                story.priority === 'MEDIUM' ? 'bg-amber-500/10 text-amber-500' :
                'bg-blue-500/10 text-blue-500'
              )}>
                {story.priority} Priority
              </span>
              <span className="text-xs text-muted-foreground font-medium">
                {story.publishedAt}
              </span>
            </div>
            <div className="flex items-center gap-1.5 text-xs font-medium text-emerald-500 bg-emerald-500/10 px-2 py-0.5 rounded-sm">
              <span>{story.confidenceScore}% Confidence</span>
            </div>
          </div>

          {/* Main Content */}
          <div className="flex flex-col gap-3">
            <h2 className="text-2xl md:text-3xl font-semibold tracking-tight text-foreground leading-tight group-hover:text-primary transition-colors">
              {story.title}
            </h2>
            
            <div className="flex items-center justify-between mt-2">
              <div className="flex items-center gap-2 text-sm text-muted-foreground">
                <Building2 className="w-4 h-4" />
                <span>
                  <strong className="text-foreground font-medium">{story.affectedCompanies.length}</strong> holdings affected
                  <span className="opacity-70 ml-1">({story.affectedCompanies.join(", ")})</span>
                </span>
              </div>
              <div className="flex items-center gap-1.5 text-sm font-medium text-foreground opacity-0 group-hover:opacity-100 transition-opacity -translate-x-2 group-hover:translate-x-0 transform duration-300">
                <span>View Analysis</span>
                <ArrowRight className="w-4 h-4" />
              </div>
            </div>
          </div>
        </CardContent>
      </Card>
    </Link>
  );
}

export function BiggestStorySkeleton() {
  return (
    <Card className="border-border shadow-sm">
      <CardContent className="p-6 md:p-8 flex flex-col gap-6">
        <div className="flex justify-between">
          <div className="h-5 w-20 bg-muted animate-pulse rounded-sm" />
          <div className="h-5 w-24 bg-muted animate-pulse rounded-sm" />
        </div>
        <div className="flex flex-col gap-3">
          <div className="h-8 w-3/4 bg-muted animate-pulse rounded" />
          <div className="h-8 w-1/2 bg-muted animate-pulse rounded" />
          <div className="h-5 w-48 bg-muted animate-pulse rounded mt-1" />
        </div>
      </CardContent>
    </Card>
  );
}
