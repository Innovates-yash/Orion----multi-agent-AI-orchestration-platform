import { create } from "zustand";
import { persist } from "zustand/middleware";
import { apiClient } from "@/lib/api-client";

interface User {
  id: string;
  email: string;
  full_name: string;
  workspace_id: string;
}

interface AuthState {
  user: User | null;
  accessToken: string | null;
  refreshToken: string | null;
  isAuthenticated: boolean;
  login: (email: string, password: string) => Promise<void>;
  register: (email: string, password: string, fullName: string) => Promise<void>;
  logout: () => void;
  setTokens: (accessToken: string, refreshToken: string) => void;
}

export const useAuthStore = create<AuthState>()(
  persist(
    (set) => ({
      user: null,
      accessToken: null,
      refreshToken: null,
      isAuthenticated: false,

      login: async (email: string, password: string) => {
        const formData = new FormData();
        formData.append("username", email);
        formData.append("password", password);

        const response = await apiClient.post("/api/v1/auth/login", formData, {
          headers: {
            "Content-Type": "application/x-www-form-urlencoded",
          },
        });

        const { access_token, refresh_token } = response.data;

        set({
          accessToken: access_token,
          refreshToken: refresh_token,
          isAuthenticated: true,
        });

        // Fetch user info
        const userResponse = await apiClient.get("/api/v1/auth/me", {
          headers: {
            Authorization: `Bearer ${access_token}`,
          },
        });

        set({ user: userResponse.data });
      },

      register: async (email: string, password: string, fullName: string) => {
        await apiClient.post("/api/v1/auth/register", {
          email,
          password,
          full_name: fullName,
        });
      },

      logout: () => {
        set({
          user: null,
          accessToken: null,
          refreshToken: null,
          isAuthenticated: false,
        });
      },

      setTokens: (accessToken: string, refreshToken: string) => {
        set({ accessToken, refreshToken, isAuthenticated: true });
      },
    }),
    {
      name: "auth-storage",
    }
  )
);
