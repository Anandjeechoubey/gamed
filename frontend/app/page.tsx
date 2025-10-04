"use client";

import { useEffect } from "react";
import { useRouter } from "next/navigation";
import { Loader2 } from "lucide-react";

export default function Home() {
  const router = useRouter();

  useEffect(() => {
    // Check if user is logged in
    const userHandle = localStorage.getItem("userHandle");
    
    if (userHandle) {
      // User is logged in, redirect to dashboard
      router.push("/dashboard");
    } else {
      // User not logged in, redirect to auth
      router.push("/auth");
    }
  }, [router]);

  return (
    <div className="min-h-screen bg-gradient-to-br from-gray-900 via-purple-900 to-gray-900 flex items-center justify-center">
      <Loader2 className="w-12 h-12 text-purple-400 animate-spin" />
    </div>
  );
}
