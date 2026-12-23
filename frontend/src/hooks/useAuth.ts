"use client";
import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { api, ApiError, getToken, setToken, User } from "@/lib/api";

export function useAuth() {
  const router = useRouter();
  const [user, setUser] = useState<User | null>(null);
  const [error, setError] = useState("");
  useEffect(() => {
    if (!getToken()) { router.replace("/login"); return; }
    api<User>("/auth/me").then(setUser).catch((e: ApiError) => {
      if (e.status === 401) { setToken(null); router.replace("/login"); } else setError(e.message);
    });
  }, [router]);
  const logout = () => { setToken(null); router.replace("/login"); };
  return { user, error, logout };
}
