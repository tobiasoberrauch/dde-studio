// Verbindung zu einem laufenden domaindriven-Worker (Stufe 2): die echte Registry lesen.

export interface RegistryMeta {
  id: string;
  category: string;
  description?: string;
  decision?: string;
  bounded_context?: string;
  [key: string]: unknown;
}

const DEFAULT_TIMEOUT_MS = 6000;

export async function invokeFunction(
  workerUrl: string,
  id: string,
  args: Record<string, unknown>,
  timeoutMs = 300000,
): Promise<Record<string, unknown>> {
  const base = workerUrl.replace(/\/+$/, "");
  const ctrl = new AbortController();
  const t = setTimeout(() => ctrl.abort(), timeoutMs);
  try {
    const res = await fetch(`${base}/invoke`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ id, args }),
      signal: ctrl.signal,
    });
    return (await res.json()) as Record<string, unknown>;
  } catch (err) {
    if (err instanceof DOMException && err.name === "AbortError") {
      throw new Error(`Zeitüberschreitung — läuft ein Worker unter ${base}?`);
    }
    throw err instanceof Error ? err : new Error("Unbekannter Fehler");
  } finally {
    clearTimeout(t);
  }
}

// KI-Entwurf: Prompt → Contract-Meta (über die Funktion contract.draft des Workers).
export async function draftContract(
  workerUrl: string,
  prompt: string,
  boundedContext?: string,
): Promise<RegistryMeta> {
  const res = await invokeFunction(workerUrl, "contract.draft", {
    prompt,
    bounded_context: boundedContext ?? "",
  });
  if (!res.ok) throw new Error(String(res.error ?? "Entwurf fehlgeschlagen"));
  return res.data as RegistryMeta;
}

export async function fetchRegistry(workerUrl: string): Promise<RegistryMeta[]> {
  const base = workerUrl.replace(/\/+$/, "");
  const ctrl = new AbortController();
  const t = setTimeout(() => ctrl.abort(), DEFAULT_TIMEOUT_MS);
  try {
    const res = await fetch(`${base}/functions`, { signal: ctrl.signal });
    if (!res.ok) throw new Error(`Worker antwortete mit HTTP ${res.status}`);
    const data = (await res.json()) as { ok?: boolean; functions?: RegistryMeta[] };
    if (!data.functions) throw new Error("Antwort ohne 'functions'-Feld");
    return data.functions;
  } catch (err) {
    if (err instanceof DOMException && err.name === "AbortError") {
      throw new Error(`Zeitüberschreitung — läuft ein Worker unter ${base}?`);
    }
    throw err instanceof Error ? err : new Error("Unbekannter Fehler");
  } finally {
    clearTimeout(t);
  }
}
