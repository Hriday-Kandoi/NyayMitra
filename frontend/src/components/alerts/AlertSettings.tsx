"use client";

import React, { useEffect, useState } from "react";
import { BellRing, Check } from "lucide-react";
import { getAlertSettings, saveAlertSettings } from "@/lib/api/alerts";
import { AlertSettings as Settings } from "@/lib/types";
import { Button } from "@/components/ui/Button";

const DAY_OPTIONS = [
  { value: 0, label: "Same day" },
  { value: 1, label: "1 day before" },
  { value: 3, label: "3 days before" },
  { value: 7, label: "1 week before" },
];

export function AlertSettings() {
  const [settings, setSettings] = useState<Settings>({ email_enabled: false, email: "", days_before: [1, 3] });
  const [loadError, setLoadError] = useState<string | null>(null);
  const [saveError, setSaveError] = useState<string | null>(null);
  const [saving, setSaving] = useState(false);
  const [saved, setSaved] = useState(false);

  useEffect(() => {
    getAlertSettings()
      .then((s) => setSettings({ ...s, email: s.email ?? "" }))
      .catch((err: unknown) => setLoadError(err instanceof Error ? err.message : "Could not load settings"));
  }, []);

  const toggleDay = (day: number) => {
    setSaved(false);
    setSettings((s) => ({
      ...s,
      days_before: s.days_before.includes(day) ? s.days_before.filter((d) => d !== day) : [...s.days_before, day],
    }));
  };

  const save = async (e: React.FormEvent) => {
    e.preventDefault();
    setSaving(true);
    setSaveError(null);
    setSaved(false);
    try {
      const result = await saveAlertSettings({ ...settings, email: settings.email || null });
      setSettings({ ...result, email: result.email ?? "" });
      setSaved(true);
    } catch (err: unknown) {
      setSaveError(err instanceof Error ? err.message : "Could not save");
    } finally {
      setSaving(false);
    }
  };

  return (
    <form onSubmit={save} className="space-y-4">
      <div className="flex items-center gap-2">
        <BellRing size={20} className="text-[#E07B39]" />
        <h3 className="text-base font-bold text-[#1A2744]">Hearing reminders</h3>
      </div>
      {loadError && (
        <p className="text-sm text-[#6B7A9A]">
          Reminders need you to be signed in with your NyayMitra account ({loadError}).
        </p>
      )}

      <label className="flex items-center gap-2 text-sm text-[#1A2744]">
        <input
          type="checkbox"
          checked={settings.email_enabled}
          onChange={(e) => {
            setSaved(false);
            setSettings((s) => ({ ...s, email_enabled: e.target.checked }));
          }}
        />
        Email me before each hearing
      </label>

      <input
        type="email"
        placeholder="you@example.com"
        value={settings.email ?? ""}
        onChange={(e) => {
          setSaved(false);
          setSettings((s) => ({ ...s, email: e.target.value }));
        }}
        className="w-full rounded-lg border border-[#D4D8E4] bg-white px-3 py-2 text-sm"
      />

      <div className="flex flex-wrap gap-2">
        {DAY_OPTIONS.map((opt) => {
          const on = settings.days_before.includes(opt.value);
          return (
            <button
              key={opt.value}
              type="button"
              onClick={() => toggleDay(opt.value)}
              className={`rounded-full border px-3 py-1 text-xs ${
                on ? "border-[#E07B39] bg-[#E07B39] text-white" : "border-[#D4D8E4] bg-white text-[#1A2744]"
              }`}
            >
              {opt.label}
            </button>
          );
        })}
      </div>

      <div className="flex items-center gap-3">
        <Button type="submit" variant="primary" size="sm" disabled={saving || settings.days_before.length === 0}>
          {saving ? "Saving..." : "Save reminders"}
        </Button>
        {saved && (
          <span className="flex items-center gap-1 text-sm text-green-700">
            <Check size={16} /> Saved
          </span>
        )}
      </div>
      {saveError && <p className="text-sm text-red-600">{saveError}</p>}
      <p className="text-xs text-[#6B7A9A]">Reminders go out each morning around 9 AM IST for cases you track.</p>
    </form>
  );
}
