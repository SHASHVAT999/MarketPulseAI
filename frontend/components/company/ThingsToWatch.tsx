import { Card, CardContent } from "@/components/ui/card";
import { Eye } from "lucide-react";
import { EmptyState } from "../common/empty-state";

export function ThingsToWatch({ items }: { items: string[] }) {
  if (items.length === 0) {
    return (
      <div className="flex flex-col gap-4">
        <h2 className="text-xl font-semibold tracking-tight">Things to Watch</h2>
        <Card className="border-border border-dashed bg-transparent shadow-none">
          <CardContent className="p-10">
            <EmptyState 
              icon={Eye}
              title="No watch items"
              description="There are currently no specific developments actively monitored for this company."
            />
          </CardContent>
        </Card>
      </div>
    );
  }

  return (
    <div className="flex flex-col gap-4">
      <h2 className="text-xl font-semibold tracking-tight">Things to Watch</h2>
      <Card className="border-border shadow-sm">
        <CardContent className="p-6 md:p-8 flex flex-col gap-4">
          <div className="flex items-center gap-2 text-primary mb-2">
            <Eye className="w-5 h-5" />
            <span className="font-medium text-sm tracking-wider uppercase">Key Monitoring Points</span>
          </div>
          
          <ul className="space-y-4">
            {items.map((item, index) => (
              <li key={index} className="flex gap-4 items-start">
                <div className="w-1.5 h-1.5 rounded-full bg-primary mt-2 shrink-0" />
                <span className="text-base text-foreground leading-relaxed">{item}</span>
              </li>
            ))}
          </ul>
        </CardContent>
      </Card>
    </div>
  );
}
