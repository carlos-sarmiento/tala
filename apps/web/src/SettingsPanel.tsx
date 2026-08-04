import * as Dialog from "@radix-ui/react-dialog";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { useState } from "react";
import { api } from "./api";
import type { ApiTokenCreated } from "./types";

// The full IANA timezone list from the runtime, so the whole system can be
// driven by an explicit, valid zone. Timestamps are always stored in UTC; the
// profile timezone only governs how they map to calendar days ("today", date
// windows, streaks). Falls back to UTC on engines without Intl.supportedValuesOf.
const TIMEZONES: string[] = (() => {
  const intl = Intl as { supportedValuesOf?: (key: "timeZone") => string[] };
  return intl.supportedValuesOf ? intl.supportedValuesOf("timeZone") : ["UTC"];
})();

export function SettingsPanel({ open, onOpenChange }: { open: boolean; onOpenChange: (open: boolean) => void }) {
  const queryClient = useQueryClient();
  const contextQuery = useQuery({ queryKey: ["context"], queryFn: api.context, enabled: open });
  const apiTokensQuery = useQuery({
    queryKey: ["api-tokens"],
    queryFn: api.apiTokens,
    enabled: open,
  });
  const [busy, setBusy] = useState(false);
  const [tokenName, setTokenName] = useState("");
  const [createdToken, setCreatedToken] = useState<ApiTokenCreated>();
  const [tokenMessage, setTokenMessage] = useState<string>();
  const [copyMessage, setCopyMessage] = useState<string>();
  const profile = contextQuery.data?.profile;
  const timezoneOptions =
    profile && !TIMEZONES.includes(profile.timezone) ? [profile.timezone, ...TIMEZONES] : TIMEZONES;

  async function updateProfile(payload: Record<string, string>) {
    await api.updateProfile(payload);
    await queryClient.invalidateQueries({ queryKey: ["context"] });
  }

  async function copyToken(token: string) {
    try {
      if (!navigator.clipboard) throw new Error("clipboard unavailable");
      await navigator.clipboard.writeText(token);
      setCopyMessage("Copied to clipboard.");
    } catch {
      setCopyMessage("Couldn't copy — select the token above and copy it manually.");
    }
  }

  async function createApiToken() {
    setBusy(true);
    setTokenMessage(undefined);
    setCopyMessage(undefined);
    try {
      const token = await api.createApiToken(tokenName);
      setCreatedToken(token);
      setTokenName("");
      await queryClient.invalidateQueries({ queryKey: ["api-tokens"] });
    } catch (caught) {
      setTokenMessage(caught instanceof Error ? caught.message : "Unable to create API token");
    } finally {
      setBusy(false);
    }
  }

  async function revokeApiToken(id: string, name: string) {
    if (!window.confirm(`Revoke the API token “${name}”? Clients using it will stop working.`)) return;
    setBusy(true);
    setTokenMessage(undefined);
    try {
      await api.revokeApiToken(id);
      if (createdToken?.id === id) setCreatedToken(undefined);
      await queryClient.invalidateQueries({ queryKey: ["api-tokens"] });
    } catch (caught) {
      setTokenMessage(caught instanceof Error ? caught.message : "Unable to revoke API token");
    } finally {
      setBusy(false);
    }
  }

  function handleOpenChange(nextOpen: boolean) {
    if (!nextOpen) {
      setCreatedToken(undefined);
      setTokenMessage(undefined);
      setCopyMessage(undefined);
      setTokenName("");
    }
    onOpenChange(nextOpen);
  }

  return (
    <Dialog.Root open={open} onOpenChange={handleOpenChange}>
      <Dialog.Portal>
        <Dialog.Overlay className="modal-overlay" />
        <Dialog.Content className="settings-modal" aria-describedby={undefined}>
          <header className="modal-header"><div><p className="eyebrow">Tala</p><Dialog.Title>Settings</Dialog.Title></div><Dialog.Close className="icon-button" aria-label="Close settings">×</Dialog.Close></header>
          {profile && <div className="settings-body">
            <section className="settings-section"><h3>Appearance & calendar</h3><div className="form-grid">
              <label className="form-field"><span>Theme</span><select value={profile.theme} onChange={(event) => void updateProfile({ theme: event.target.value })}><option value="system">System</option><option value="light">Light</option><option value="dark">Dark</option></select></label>
              <label className="form-field"><span>Time format</span><select value={profile.time_format} onChange={(event) => void updateProfile({ time_format: event.target.value })}><option value="12h">12 hour</option><option value="24h">24 hour</option></select></label>
              <label className="form-field"><span>Week starts</span><select value={profile.week_start} onChange={(event) => void updateProfile({ week_start: event.target.value })}><option value="monday">Monday</option><option value="sunday">Sunday</option><option value="saturday">Saturday</option></select></label>
              <label className="form-field"><span>Timezone</span><select value={profile.timezone} onChange={(event) => void updateProfile({ timezone: event.target.value })}>{timezoneOptions.map((zone) => <option key={zone} value={zone}>{zone}</option>)}</select></label>
            </div></section>
            <section className="settings-section"><h3>API tokens</h3><p>Create named bearer tokens for Home Assistant, scripts, and other REST API clients. Tala shows each secret only once.</p><div className="token-create-row"><label className="form-field"><span>Token name</span><input value={tokenName} maxLength={120} placeholder="Home Assistant" onChange={(event) => setTokenName(event.target.value)} onKeyDown={(event) => { if (event.key === "Enter" && tokenName.trim()) void createApiToken(); }} /></label><button type="button" className="primary-button" disabled={busy || !tokenName.trim()} onClick={() => void createApiToken()}>Create token</button></div>{createdToken && <div className="created-token" role="status"><strong>Copy this token now</strong><code>{createdToken.token}</code><div className="button-row"><button type="button" className="secondary-button" onClick={() => void copyToken(createdToken.token)}>Copy</button><button type="button" className="secondary-button" onClick={() => setCreatedToken(undefined)}>Done</button></div>{copyMessage && <p className="settings-message" role="status">{copyMessage}</p>}</div>}<div className="token-list">{apiTokensQuery.data?.map((token) => <article key={token.id}><span><strong>{token.name}</strong><small><code>{token.token_prefix}…</code> · created {new Date(token.created_at).toLocaleDateString()} · last used {token.last_used_at ? new Date(token.last_used_at).toLocaleDateString() : "never"}</small></span><button type="button" className="secondary-button danger-link" disabled={busy} onClick={() => void revokeApiToken(token.id, token.name)}>Revoke</button></article>)}{apiTokensQuery.data?.length === 0 && <p>No API tokens yet.</p>}</div>{tokenMessage && <p className="form-error" role="alert">{tokenMessage}</p>}</section>
            <section className="settings-section"><h3>MCP</h3><p>Connect an MCP client to <code>{window.location.origin}/mcp</code> with the server-side bearer token. MCP can read everything and can log, clear, and create—but cannot archive, delete, or reorder.</p></section>
          </div>}
        </Dialog.Content>
      </Dialog.Portal>
    </Dialog.Root>
  );
}
