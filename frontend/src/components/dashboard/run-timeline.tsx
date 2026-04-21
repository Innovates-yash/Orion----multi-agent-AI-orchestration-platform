"use client";

import { Badge } from "@/components/ui/badge";
import { getStatusColor } from "@/lib/utils";
import { CheckCircle2, Circle, XCircle, Clock } from "lucide-react";

interface Task {
  id: string;
  description: string;
  agent_type: string;
  status: string;
  result: string | null;
  dependencies: string[];
}

interface RunTimelineProps {
  tasks: Task[];
}

export function RunTimeline({ tasks }: RunTimelineProps) {
  if (tasks.length === 0) {
    return (
      <div className="text-center text-muted-foreground py-8">
        No tasks yet. The planner is analyzing your goal...
      </div>
    );
  }

  const getStatusIcon = (status: string) => {
    switch (status) {
      case "completed":
        return <CheckCircle2 className="h-5 w-5 text-green-600" />;
      case "running":
        return <Clock className="h-5 w-5 text-blue-600 animate-spin" />;
      case "failed":
        return <XCircle className="h-5 w-5 text-red-600" />;
      default:
        return <Circle className="h-5 w-5 text-gray-400" />;
    }
  };

  return (
    <div className="space-y-4">
      {tasks.map((task, index) => (
        <div key={task.id} className="flex gap-4">
          <div className="flex flex-col items-center">
            {getStatusIcon(task.status)}
            {index < tasks.length - 1 && (
              <div className="w-0.5 h-full bg-gray-200 mt-2" />
            )}
          </div>
          <div className="flex-1 pb-8">
            <div className="flex items-center gap-2 mb-2">
              <Badge variant="outline">{task.agent_type}</Badge>
              <Badge className={getStatusColor(task.status)}>
                {task.status}
              </Badge>
            </div>
            <p className="font-medium mb-2">{task.description}</p>
            {task.result && (
              <div className="mt-2 p-3 bg-gray-50 rounded-md">
                <p className="text-sm text-muted-foreground whitespace-pre-wrap">
                  {task.result.substring(0, 300)}
                  {task.result.length > 300 && "..."}
                </p>
              </div>
            )}
          </div>
        </div>
      ))}
    </div>
  );
}
