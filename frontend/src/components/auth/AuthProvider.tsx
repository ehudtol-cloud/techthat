"use client";

import { createContext, useContext, type ReactNode } from "react";

import type { UserOut } from "@/lib/types";

const AuthContext = createContext<UserOut | null>(null);

/**
 * Makes the server-resolved current user available to client components.
 * After a client-side sign-in or sign-out, call `router.refresh()` so the server layout re-reads the user.
 *
 * @param props.user - Signed-in user, or null for guests. Resolved by the locale layout.
 * @param props.children - Application tree.
 */
export function AuthProvider({
  user,
  children,
}: {
  user: UserOut | null;
  children: ReactNode;
}) {
  return <AuthContext.Provider value={user}>{children}</AuthContext.Provider>;
}

/**
 * Returns the current user inside client components.
 *
 * @returns The signed-in user, or null when signed out.
 */
export function useCurrentUser(): UserOut | null {
  return useContext(AuthContext);
}
