"use client";

import React, { createContext, useContext, useState } from "react";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import type { MockApiClient } from "../client";
import { createStaticClient } from "../../data/mockClient";

export type ApiClient = MockApiClient;

const defaultStaticClient = createStaticClient();
const ApiContext = createContext<ApiClient>(defaultStaticClient);

export function useApi(): ApiClient {
  return useContext(ApiContext);
}

export function makeQueryClient(): QueryClient {
  return new QueryClient({
    defaultOptions: {
      queries: { staleTime: 5_000, refetchOnWindowFocus: false, retry: false },
      mutations: { retry: false },
    },
  });
}

export function AppProviders({
  children,
  client,
  queryClient,
}: {
  children: React.ReactNode;
  client?: ApiClient;
  queryClient?: QueryClient;
}) {
  const [qc] = useState(() => queryClient ?? makeQueryClient());
  const [api] = useState<ApiClient>(() => client ?? defaultStaticClient);
  return (
    <ApiContext.Provider value={api}>
      <QueryClientProvider client={qc}>{children}</QueryClientProvider>
    </ApiContext.Provider>
  );
}
