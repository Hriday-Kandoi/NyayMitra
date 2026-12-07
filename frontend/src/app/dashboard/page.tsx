"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { ProtectedRoute } from "@/components/layout/ProtectedRoute";
import { Button } from "@/components/ui/Button";
import { Card, CardContent } from "@/components/ui/Card";
import { AlertSettings } from "@/components/alerts/AlertSettings";
import { getTrackedCases } from "@/lib/api/case";
import { useAuth } from "@/lib/hooks/useAuth";
import { UserCase } from "@/lib/types";
import { daysFromToday, parseCourtDate } from "@/lib/utils/formatDate";
import {
  FileText,
  Calendar,
  MessageSquare,
  Search,
  Clock,
  AlertCircle,
} from "lucide-react";

function DashboardPageContent() {
  const { user } = useAuth();
  const userName = user?.displayName || user?.email?.split("@")[0] || "there";
  const [cases, setCases] = useState<UserCase[]>([]);
  const [casesLoading, setCasesLoading] = useState(true);
  const [casesError, setCasesError] = useState<string | null>(null);

  useEffect(() => {
    getTrackedCases()
      .then(setCases)
      .catch((err: unknown) =>
        setCasesError(err instanceof Error ? err.message : "Could not load your cases")
      )
      .finally(() => setCasesLoading(false));
  }, []);

  const upcoming = cases
    .map((c) => ({ c, date: parseCourtDate(c.next_hearing_date) }))
    .filter((x): x is { c: UserCase; date: Date } => x.date !== null && daysFromToday(x.date) >= 0)
    .sort((a, b) => a.date.getTime() - b.date.getTime());
  const next = upcoming[0];
  const nextDays = next ? daysFromToday(next.date) : null;

  const stats = [
    {
      icon: FileText,
      label: "Tracked Cases",
      value: casesLoading ? "…" : cases.length,
      color: "#E07B39",
      bgColor: "#FFF0E8",
      subtext: cases.length === 0 && !casesLoading ? "Track a case from Search Cases" : undefined,
    },
    {
      icon: Clock,
      label: "Next Hearing",
      value: next ? (nextDays === 0 ? "Today" : `${nextDays}d away`) : "—",
      color: "#1A2744",
      bgColor: "#EEF1F8",
      subtext: next ? next.date.toLocaleDateString("en-IN", { day: "numeric", month: "long", year: "numeric" }) : "No upcoming hearing",
    },
    {
      icon: Calendar,
      label: "Hearings in next 30 days",
      value: casesLoading ? "…" : upcoming.filter((x) => daysFromToday(x.date) <= 30).length,
      color: "#6B7A9A",
      bgColor: "#EEF1F8",
    },
  ];

  // Quick actions
  const quickActions = [
    {
      icon: Search,
      title: "Search Cases",
      description: "Find and track your court cases",
      href: "/case",
    },
    {
      icon: MessageSquare,
      title: "AI Advisor",
      description: "Ask legal questions to our AI",
      href: "/chat",
    },
    {
      icon: FileText,
      title: "Documents",
      description: "Manage and analyze documents",
      href: "/documents",
    },
    {
      icon: AlertCircle,
      title: "Help & Support",
      description: "Get answers to common questions",
      href: "#",
    },
  ];

  return (
    <div className="min-h-screen bg-[#EEF1F8] pt-24 pb-16 px-4 sm:px-6 lg:px-8">
      <div className="max-w-7xl mx-auto space-y-8">
        {/* Welcome Header */}
        <div className="space-y-2">
          <h1 className="text-4xl md:text-5xl font-bold text-[#1A2744]">
            Namaste, {userName} 👋
          </h1>
          <p className="text-lg text-[#6B7A9A]">
            Here's an overview of your legal matters
          </p>
        </div>

        {/* Stats Cards */}
        <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
          {stats.map((stat, idx) => {
            const IconComponent = stat.icon;
            return (
              <Card key={idx} hoverable>
                <CardContent className="pt-6">
                  <div className="space-y-4">
                    <div
                      className="w-12 h-12 rounded-xl flex items-center justify-center"
                      style={{ backgroundColor: stat.bgColor }}
                    >
                      <IconComponent
                        size={24}
                        style={{ color: stat.color }}
                      />
                    </div>
                    <div>
                      <p className="text-sm font-medium text-[#6B7A9A] mb-1">
                        {stat.label}
                      </p>
                      <p
                        className="text-3xl font-bold"
                        style={{ color: stat.color }}
                      >
                        {stat.value}
                      </p>
                      {stat.subtext && (
                        <p className="text-xs text-[#6B7A9A] mt-2">{stat.subtext}</p>
                      )}
                    </div>
                  </div>
                </CardContent>
              </Card>
            );
          })}
        </div>

        {/* Quick Actions */}
        <div className="space-y-4">
          <h2 className="text-2xl font-bold text-[#1A2744]">Quick Actions</h2>
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
            {quickActions.map((action, idx) => {
              const IconComponent = action.icon;
              return (
                <Link key={idx} href={action.href} className="h-full">
                  <Card hoverable className="h-full">
                    <CardContent className="pt-6 h-full flex flex-col">
                      <div className="space-y-3 flex-1">
                        <div className="w-12 h-12 rounded-xl bg-[#EEF1F8] flex items-center justify-center hover:bg-[#E07B39] transition-colors">
                          <IconComponent
                            size={24}
                            className="text-[#E07B39] hover:text-white transition-colors"
                          />
                        </div>
                        <div>
                          <h3 className="font-bold text-[#1A2744] mb-1">
                            {action.title}
                          </h3>
                          <p className="text-sm text-[#6B7A9A]">
                            {action.description}
                          </p>
                        </div>
                      </div>
                    </CardContent>
                  </Card>
                </Link>
              );
            })}
          </div>
        </div>

        {/* Your cases */}
        <div className="space-y-4">
          <div className="flex justify-between items-center">
            <h2 className="text-2xl font-bold text-[#1A2744]">Your Cases</h2>
            <Link href="/case">
              <Button variant="ghost" size="sm">
                Track a case
              </Button>
            </Link>
          </div>
          {casesLoading && <p className="text-sm text-[#6B7A9A]">Loading your cases…</p>}
          {casesError && (
            <p className="text-sm text-[#6B7A9A]">
              Sign in with your NyayMitra account to see tracked cases ({casesError}).
            </p>
          )}
          {!casesLoading && !casesError && cases.length === 0 && (
            <Card>
              <CardContent className="pt-6 text-sm text-[#6B7A9A]">
                You are not tracking any cases yet. Search your case by CNR number and press
                &quot;Track this case&quot; to get hearing reminders here.
              </CardContent>
            </Card>
          )}
          <div className="space-y-3">
            {cases.map((c) => {
              const d = parseCourtDate(c.next_hearing_date);
              const days = d ? daysFromToday(d) : null;
              return (
                <Card key={c.id} hoverable>
                  <CardContent className="pt-6">
                    <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
                      <div className="min-w-0">
                        <h3 className="font-semibold text-[#1A2744]">
                          {c.case_type} · {c.filing_number}
                        </h3>
                        <p className="text-sm text-[#6B7A9A]">
                          {c.court_name} · CNR {c.cnr_number}
                        </p>
                        <p className="text-sm text-[#1A2744]">
                          {c.petitioner} vs {c.respondent}
                        </p>
                      </div>
                      <div className="flex items-center gap-3">
                        <span
                          className={`whitespace-nowrap rounded-full px-3 py-1 text-xs font-semibold ${
                            days !== null && days >= 0 && days <= 3
                              ? "bg-[#E07B39] text-white"
                              : "bg-[#EEF1F8] text-[#1A2744]"
                          }`}
                        >
                          {d
                            ? `Hearing ${d.toLocaleDateString("en-IN", { day: "numeric", month: "short", year: "numeric" })}`
                            : "No hearing date"}
                        </span>
                        <Link href={`/chat?cnr=${encodeURIComponent(c.cnr_number)}`}>
                          <Button size="sm" variant="outline">
                            Ask AI
                          </Button>
                        </Link>
                      </div>
                    </div>
                  </CardContent>
                </Card>
              );
            })}
          </div>
        </div>

        {/* Hearing reminders */}
        <Card>
          <CardContent className="pt-6">
            <AlertSettings />
          </CardContent>
        </Card>

        {/* CTA Section */}
        <Card className="border-l-4 border-[#E07B39]">
          <CardContent className="pt-8">
            <div className="text-center space-y-6">
              <div>
                <h3 className="text-2xl font-bold text-[#1A2744] mb-2">
                  Need Legal Help?
                </h3>
                <p className="text-[#6B7A9A] max-w-2xl mx-auto">
                  Our AI advisor is available 24/7 to answer your legal questions and provide insights on your cases.
                </p>
              </div>
              <Link href="/chat">
                <Button size="lg">
                  Start Chatting with AI
                </Button>
              </Link>
            </div>
          </CardContent>
        </Card>
      </div>
    </div>
  );
}

export default function DashboardPage() {
  return (
    <ProtectedRoute>
      <DashboardPageContent />
    </ProtectedRoute>
  );
}
