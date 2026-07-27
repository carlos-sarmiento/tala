import * as Dialog from "@radix-ui/react-dialog";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { useEffect, useRef, useState } from "react";
import { api } from "./api";

function download(name: string, value: Blob) {
  const url = URL.createObjectURL(value);
  const anchor = document.createElement("a");
  anchor.href = url;
  anchor.download = name;
  anchor.click();
  URL.revokeObjectURL(url);
}

export function SettingsPanel({ open, onOpenChange }: { open: boolean; onOpenChange: (open: boolean) => void }) {
  const queryClient = useQueryClient();
  const contextQuery = useQuery({ queryKey: ["context"], queryFn: api.context, enabled: open });
  const [message, setMessage] = useState<string>();
  const [busy, setBusy] = useState(false);
  const [timezoneDraft, setTimezoneDraft] = useState("");
  const fileRef = useRef<HTMLInputElement>(null);
  const profile = contextQuery.data?.profile;

  useEffect(() => {
    const theme = profile?.theme ?? "system";
    document.documentElement.dataset.theme = theme;
  }, [profile?.theme]);

  useEffect(() => {
    if (profile?.timezone) setTimezoneDraft(profile.timezone);
  }, [profile?.timezone]);

  async function updateProfile(payload: Record<string, string>) {
    await api.updateProfile(payload);
    await queryClient.invalidateQueries({ queryKey: ["context"] });
  }

  async function exportJson() {
    const snapshot = await api.exportJson();
    download(
      `tala-backup-${new Date().toISOString().slice(0, 10)}.json`,
      new Blob([JSON.stringify(snapshot, null, 2)], { type: "application/json" }),
    );
  }

  async function importJson(file: File) {
    setBusy(true);
    setMessage(undefined);
    try {
      const snapshot = JSON.parse(await file.text()) as Record<string, unknown>;
      const result = await api.importJson(snapshot);
      await queryClient.invalidateQueries();
      setMessage(`Restored ${result.imported_habits} habits and ${result.imported_entries} entries.`);
    } catch (caught) {
      setMessage(caught instanceof Error ? caught.message : "Unable to import backup");
    } finally {
      setBusy(false);
      if (fileRef.current) fileRef.current.value = "";
    }
  }

  return (
    <Dialog.Root open={open} onOpenChange={onOpenChange}>
      <Dialog.Portal>
        <Dialog.Overlay className="modal-overlay" />
        <Dialog.Content className="settings-modal" aria-describedby={undefined}>
          <header className="modal-header"><div><p className="eyebrow">Tala</p><Dialog.Title>Settings</Dialog.Title></div><Dialog.Close className="icon-button" aria-label="Close settings">×</Dialog.Close></header>
          {profile && <div className="settings-body">
            <section className="settings-section"><h3>Appearance & calendar</h3><div className="form-grid">
              <label className="form-field"><span>Theme</span><select value={profile.theme} onChange={(event) => void updateProfile({ theme: event.target.value })}><option value="system">System</option><option value="light">Light</option><option value="dark">Dark</option></select></label>
              <label className="form-field"><span>Time format</span><select value={profile.time_format} onChange={(event) => void updateProfile({ time_format: event.target.value })}><option value="12h">12 hour</option><option value="24h">24 hour</option></select></label>
              <label className="form-field"><span>Week starts</span><select value={profile.week_start} onChange={(event) => void updateProfile({ week_start: event.target.value })}><option value="monday">Monday</option><option value="sunday">Sunday</option><option value="saturday">Saturday</option></select></label>
              <label className="form-field"><span>Timezone</span><input value={timezoneDraft} onChange={(event) => setTimezoneDraft(event.target.value)} onBlur={() => { if (timezoneDraft !== profile.timezone) void updateProfile({ timezone: timezoneDraft }); }} /></label>
            </div></section>
            <section className="settings-section"><h3>Your data</h3><p>JSON is a complete round-trippable backup. CSV is a flat, human-readable entry history.</p><div className="button-row"><button type="button" className="secondary-button" onClick={() => void exportJson()}>Export JSON</button><button type="button" className="secondary-button" onClick={async () => download("tala-entries.csv", await api.exportCsv())}>Export CSV</button><button type="button" className="primary-button" disabled={busy} onClick={() => fileRef.current?.click()}>Import JSON</button><input ref={fileRef} hidden type="file" accept="application/json,.json" onChange={(event) => { const file = event.target.files?.[0]; if (file) void importJson(file); }} /></div>{message && <p className="settings-message" role="status">{message}</p>}</section>
            <section className="settings-section"><h3>MCP</h3><p>Connect an MCP client to <code>{window.location.origin.replace(/:\d+$/, ":8000")}/mcp</code> with the server-side bearer token. MCP can read everything and can log, clear, and create—but cannot archive, delete, or reorder.</p></section>
          </div>}
        </Dialog.Content>
      </Dialog.Portal>
    </Dialog.Root>
  );
}
