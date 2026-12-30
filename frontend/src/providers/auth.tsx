import {
  createContext,
  createMemo,
  createResource,
  useContext,
  type Accessor,
  type ParentProps,
} from "solid-js";

import type { Settings } from "@/types/api/settings";
import { settingsAPI } from "@/utils/api";

interface AuthContextValue {
  /** Null when this device isn't signed in. */
  settings: Accessor<Settings | null | undefined>;
  isAuthenticated: Accessor<boolean>;
  isLoading: Accessor<boolean>;
  error: Accessor<Error | undefined>;
  refetch: () => void;
}

const AuthContext = createContext<AuthContextValue>();

export function AuthProvider(props: ParentProps) {
  const [settingsResource, { refetch }] = createResource(settingsAPI.get);

  const settings = createMemo(() => settingsResource());
  const isLoading = createMemo(() => settingsResource.loading);
  const error = createMemo<Error | undefined>(() => settingsResource.error as Error | undefined);
  const isAuthenticated = createMemo(() => Boolean(settings()));

  const value: AuthContextValue = {
    settings,
    isAuthenticated,
    isLoading,
    error,
    refetch,
  };

  return (
    <AuthContext.Provider value={value}>{props.children}</AuthContext.Provider>
  );
}

export function useOptionalAuth(): AuthContextValue | undefined {
  return useContext(AuthContext);
}

export function useAuth(): AuthContextValue {
  const context = useContext(AuthContext);
  if (!context) {
    throw new Error("useAuth must be used within an AuthProvider");
  }
  return context;
}

