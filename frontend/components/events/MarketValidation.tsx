import { Card, CardContent } from "@/components/ui/card";
import { LineChart, Line, ResponsiveContainer, YAxis } from "recharts";
import { Activity } from "lucide-react";

// Mock data since backend doesn't provide validation/prices yet.
const mockPriceData = [
  { price: 100 }, { price: 102 }, { price: 101 }, { price: 104 }, { price: 105 }
];

export function MarketValidation() {
  return (
    <div className="flex flex-col gap-4">
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-2">
          <Activity className="w-5 h-5 text-muted-foreground" />
          <h2 className="text-lg font-semibold tracking-tight">Market Validation</h2>
        </div>
        <span className="text-[10px] font-semibold bg-amber-500/10 text-amber-500 px-2 py-1 rounded-sm uppercase tracking-wider">
          Pending Validation
        </span>
      </div>
      
      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        {/* Mocking a company validation card */}
        <Card className="border-border shadow-sm bg-card overflow-hidden">
          <CardContent className="p-0">
            <div className="p-4 flex items-center justify-between border-b border-border/50">
              <div className="flex flex-col">
                <span className="font-semibold text-sm">Example Company Ltd</span>
                <span className="text-xs text-muted-foreground">Since event: +5.0%</span>
              </div>
              <div className="flex flex-col items-end">
                <span className="text-sm font-medium">₹105.00</span>
                <span className="text-[10px] text-muted-foreground">from ₹100.00</span>
              </div>
            </div>
            <div className="h-20 w-full bg-secondary/20">
              <ResponsiveContainer width="100%" height="100%">
                <LineChart data={mockPriceData}>
                  <YAxis domain={['dataMin - 1', 'dataMax + 1']} hide />
                  <Line 
                    type="monotone" 
                    dataKey="price" 
                    stroke="#10b981" 
                    strokeWidth={2} 
                    dot={false} 
                    isAnimationActive={false}
                  />
                </LineChart>
              </ResponsiveContainer>
            </div>
          </CardContent>
        </Card>
      </div>
      <p className="text-xs text-muted-foreground mt-2">
        * Market validation data is currently simulated pending backend integration for live price feeds.
      </p>
    </div>
  );
}
