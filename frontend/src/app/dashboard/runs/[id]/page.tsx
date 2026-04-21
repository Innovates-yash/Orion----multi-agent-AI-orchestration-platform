"use client";

import { useEffect, useState } from "react";
import { useParams, useRouter } from "next/navigation";
import { useQuery } from "@tanstack/react-query";
import { apiClient } from "@/lib/api-client";
import { DashboardLayout } from "@/components/dashboard/layout";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { formatCurrency, formatRelativeTime, getStatusColor } from "@/lib/utils";
import { ArrowLeft, RefreshCw } from "lucide-react";
import Link from "next/link";
import { RunTimeline } from "@/components/dashboard/run-timeline";
import { useWebSocket } from "@/hooks/use-websocket";

interface Task {
  id: string;
  description: string;
  agent_type: string;
  status: string;
  result: string | null;
  dependencies: string[];
}

interface Run {
  id: string;
  goal: string;
  status: string;
  tasks: Task[];
  total_cost_usd: number;
  total_tokens_used: number;
  error_message: string | null;
  started_at: string | null;
  completed_at: string | null;
  created_at: string;
}

export default function RunDetailPage() {
  const params = useParams();
  const router = useRouter();
  const runId = params.id as string;

  const { data: run, isLoading, refetch } = useQuery<Run>({
    queryKey: ["run", runId],
    queryFn: async () => {
      const response = await apiClient.get(`/api/v1/runs/${runId}`);
      return response.data;
    },
    refetchInterval: run?.status === "running" ? 2000 : false,
  });

  // WebSocket connection for real-time updates
  const { messages } = useWebSocket(runId);

  useEffect(() => {
    if (messages.length > 0) {
      refetch();
    }
  }, [messages, refetch]);

  if (isLoading) {
    return (
      <DashboardLayout>
        <div className="flex items-center justify-center min-h-[400px]">
          <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-primary"></div>
        </div>
      </DashboardLayout>
    );
  }

  if (!run) {
    return (
      <DashboardLayout>
        <div className="text-center">
          <h2 className="text-2xl font-bold">Run not found</h2>
          <Link href="/dashboard">
            <Button className="mt-4">Back to Dashboard</Button>
          </Link>
        </div>
      </DashboardLayout>
    );
  }

  return (
    <DashboardLayout>
      <div className="space-y-6">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-4">
            <Link href="/dashboard">
              <Button variant="ghost" size="icon">
                <ArrowLeft className="h-4 w-4" />
              </Button>
            </Link>
            <div>
              <h1 className="text-3xl font-bold">Run Details</h1>
              <p className="text-muted-foreground">
                Created {formatRelativeTime(run.created_at)}
              </p>
            </div>
          </div>
          <Button variant="outline" onClick={() => refetch()}>
            <RefreshCw className="h-4 w-4 mr-2" />
            Refresh
          </Button>
        </div>

        <div className="grid gap-6 md:grid-cols-2">
          <Card>
            <CardHeader>
              <CardTitle>Goal</CardTitle>
            </CardHeader>
            <CardContent>
              <p className="text-lg">{run.goal}</p>
            </CardContent>
          </Card>

          <Card>
            <CardHeader>
              <CardTitle>Status</CardTitle>
            </CardHeader>
            <CardContent className="space-y-4">
              <div className="flex items-center gap-2">
                <Badge className={getStatusColor(run.status)}>
                  {run.status}
                </Badge>
              </div>
              <div className="space-y-2 text-sm">
                <div className="flex justify-between">
                  <span className="text-muted-foreground">Cost:</span>
                  <span className="font-medium">{formatCurrency(run.total_cost_usd)}</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-muted-foreground">Tokens:</span>
                  <span className="font-medium">{run.total_tokens_used.toLocaleString()}</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-muted-foreground">Tasks:</span>
                  <span className="font-medium">{run.tasks.length}</span>
                </div>
              </div>
            </CardContent>
          </Card>
        </div>

        {run.error_message && (
          <Card className="border-destructive">
            <CardHeader>
              <CardTitle className="text-destructive">Error</CardTitle>
            </CardHeader>
            <CardContent>
              <p className="text-sm">{run.error_message}</p>
            </CardContent>
          </Card>
        )}

        <Card>
          <CardHeader>
            <CardTitle>Task Timeline</CardTitle>
          </CardHeader>
          <CardContent>
            <RunTimeline tasks={run.tasks} />
          </CardContent>
        </Card>
      </div>
    </DashboardLayout>
  );
}
