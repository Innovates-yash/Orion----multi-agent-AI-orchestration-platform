"use client";

import { useQuery } from "@tanstack/react-query";
import { apiClient } from "@/lib/api-client";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { formatRelativeTime, formatCurrency, getStatusColor } from "@/lib/utils";
import { Eye, Trash2 } from "lucide-react";
import Link from "next/link";
import { toast } from "sonner";

interface Run {
  id: string;
  goal: string;
  status: string;
  total_cost_usd: number;
  total_tokens_used: number;
  created_at: string;
  started_at: string | null;
  completed_at: string | null;
}

export function RunsList() {
  const { data, isLoading, refetch } = useQuery({
    queryKey: ["runs"],
    queryFn: async () => {
      const response = await apiClient.get("/api/v1/runs");
      return response.data;
    },
    refetchInterval: 5000, // Refetch every 5 seconds
  });

  const handleDelete = async (runId: string) => {
    try {
      await apiClient.delete(`/api/v1/runs/${runId}`);
      toast.success("Run deleted successfully");
      refetch();
    } catch (error) {
      toast.error("Failed to delete run");
    }
  };

  if (isLoading) {
    return (
      <Card>
        <CardContent className="p-6">
          <div className="flex items-center justify-center">
            <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-primary"></div>
          </div>
        </CardContent>
      </Card>
    );
  }

  const runs: Run[] = data?.runs || [];

  if (runs.length === 0) {
    return (
      <Card>
        <CardContent className="p-6">
          <div className="text-center text-muted-foreground">
            No runs yet. Create your first run to get started!
          </div>
        </CardContent>
      </Card>
    );
  }

  return (
    <div className="space-y-4">
      {runs.map((run) => (
        <Card key={run.id}>
          <CardContent className="p-6">
            <div className="flex items-start justify-between">
              <div className="flex-1 space-y-2">
                <div className="flex items-center gap-2">
                  <Badge className={getStatusColor(run.status)}>
                    {run.status}
                  </Badge>
                  <span className="text-sm text-muted-foreground">
                    {formatRelativeTime(run.created_at)}
                  </span>
                </div>
                <h3 className="font-semibold text-lg">{run.goal}</h3>
                <div className="flex items-center gap-4 text-sm text-muted-foreground">
                  <span>Cost: {formatCurrency(run.total_cost_usd)}</span>
                  <span>Tokens: {run.total_tokens_used.toLocaleString()}</span>
                </div>
              </div>
              <div className="flex items-center gap-2">
                <Link href={`/dashboard/runs/${run.id}`}>
                  <Button variant="outline" size="sm">
                    <Eye className="h-4 w-4 mr-2" />
                    View
                  </Button>
                </Link>
                <Button
                  variant="outline"
                  size="sm"
                  onClick={() => handleDelete(run.id)}
                >
                  <Trash2 className="h-4 w-4" />
                </Button>
              </div>
            </div>
          </CardContent>
        </Card>
      ))}
    </div>
  );
}
