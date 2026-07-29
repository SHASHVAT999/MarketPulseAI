import { Layers } from "lucide-react";
import { Card, CardContent } from "@/components/ui/card";

export function RelatedSectors({ sectors }: { sectors: string[] }) {
  if (sectors.length === 0) return null;

  return (
    <div className="flex flex-col gap-4">
      <h2 className="text-xl font-semibold tracking-tight">Related Sectors</h2>
      <Card className="border-border shadow-sm">
        <CardContent className="p-6">
          <div className="flex flex-wrap gap-2">
            {sectors.map((sector, i) => (
              <span 
                key={i} 
                className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-md text-sm font-medium bg-muted text-foreground border border-border/50 hover:bg-muted/80 transition-colors"
              >
                <Layers className="w-3.5 h-3.5 text-muted-foreground" />
                {sector}
              </span>
            ))}
          </div>
        </CardContent>
      </Card>
    </div>
  );
}
