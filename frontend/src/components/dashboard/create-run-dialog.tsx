"use client";

import { useState } from "react";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { z } from "zod";
import { toast } from "sonner";
import { apiClient } from "@/lib/api-client";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { useRouter } from "next/navigation";

const createRunSchema = z.object({
  goal: z.string().min(10, "Goal must be at least 10 characters"),
});

type CreateRunForm = z.infer<typeof createRunSchema>;

interface CreateRunDialogProps {
  open: boolean;
  onOpenChange: (open: boolean) => void;
}

export function CreateRunDialog({ open, onOpenChange }: CreateRunDialogProps) {
  const router = useRouter();
  const [isLoading, setIsLoading] = useState(false);

  const {
    register,
    handleSubmit,
    formState: { errors },
    reset,
  } = useForm<CreateRunForm>({
    resolver: zodResolver(createRunSchema),
  });

  const onSubmit = async (data: CreateRunForm) => {
    setIsLoading(true);
    try {
      const response = await apiClient.post("/api/v1/runs", data);
      toast.success("Run created successfully!");
      reset();
      onOpenChange(false);
      router.push(`/dashboard/runs/${response.data.id}`);
    } catch (error: any) {
      toast.error(error.response?.data?.detail || "Failed to create run");
    } finally {
      setIsLoading(false);
    }
  };

  if (!open) return null;

  return (
    <div className="fixed inset-0 z-50 bg-black/50 flex items-center justify-center p-4">
      <div className="bg-white rounded-lg shadow-lg max-w-md w-full p-6 space-y-4">
        <div className="space-y-2">
          <h2 className="text-2xl font-bold">Create New Run</h2>
          <p className="text-sm text-muted-foreground">
            Describe what you want the AI agents to accomplish
          </p>
        </div>

        <form onSubmit={handleSubmit(onSubmit)} className="space-y-4">
          <div className="space-y-2">
            <Label htmlFor="goal">Goal</Label>
            <Input
              id="goal"
              placeholder="e.g., Research the latest AI trends and create a summary report"
              {...register("goal")}
              disabled={isLoading}
            />
            {errors.goal && (
              <p className="text-sm text-destructive">{errors.goal.message}</p>
            )}
          </div>

          <div className="flex justify-end gap-2">
            <Button
              type="button"
              variant="outline"
              onClick={() => onOpenChange(false)}
              disabled={isLoading}
            >
              Cancel
            </Button>
            <Button type="submit" disabled={isLoading}>
              {isLoading ? "Creating..." : "Create Run"}
            </Button>
          </div>
        </form>
      </div>
    </div>
  );
}
