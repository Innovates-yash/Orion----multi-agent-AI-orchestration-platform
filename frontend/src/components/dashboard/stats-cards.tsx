"use client";

import { useQuery } from "@tanstack/react-query";
import { apiClient } from "@/lib/api-client";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Activity, DollarSign, Zap, Clock } from "lucide-react";
import { formatCurrency } from "@/lib/utils";

export function StatsCards() {
  const { data: costs } = useQuery({
    queryKey: ["analytics", "costs"],
    queryFn: async () => {
      const response = await apiClient.get("/api/v1/analytics/costs");
      return response.data;
    },
  });

  const { data: runs } = useQuery({
    queryKey: ["runs"],
    queryFn: async () => {
      const response = await apiClient.get("/api/v1/runs");
      return response.data;
    },
  });

  const totalRuns = runs?.total || 0;
  const totalCost = costs?.total_cost_usd || 0;
  const totalTokens = costs?.total_tokens_used || 0;

  const stats = [
    {
      title: "Total Runs",
      value: totalRuns.toString(),
      icon: Activity,
      description: "All time",
    },
    {
      title: "Total Cost",
      value: formatCurrency(totalCost),
      icon: DollarSign,
      description: "LLM usage",
    },
    {
      title: "Tokens Used",
      value: totalTokens.toLocaleString(),
      icon: Zap,
      description: "All models",
    },
    {
      title: "Avg Duration",
      value: "2.5m",
      icon: Clock,
      description: "Per run",
    },
  ];

  return (
    <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-4">
      {stats.map((stat) => (
        <Card key={stat.title}>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium">
              {stat.title}
            </CardTitle>
            <stat.icon className="h-4 w-4 text-muted-foreground" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">{stat.value}</div>
            <p className="text-xs text-muted-foreground">
              {stat.description}
            </p>
          </CardContent>
        </Card>
      ))}
    </div>
  );
}
