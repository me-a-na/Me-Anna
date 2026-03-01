import type { ChannelOutboundAdapter } from "../types.js";

type WhatsAppOutboundModule = typeof import("../../../web/outbound.js");

let cachedWhatsAppOutboundModule: WhatsAppOutboundModule | null = null;

async function loadWhatsAppOutboundModule(): Promise<WhatsAppOutboundModule> {
  if (cachedWhatsAppOutboundModule) {
    return cachedWhatsAppOutboundModule;
  }
  try {
    cachedWhatsAppOutboundModule = await import("../../../web/outbound.js");
    return cachedWhatsAppOutboundModule;
  } catch (err) {
    throw new Error(
      `WhatsApp outbound not available in this workspace: ${err instanceof Error ? err.message : String(err)}`,
    );
  }
}

function shouldLogVerbose(): boolean {
  return false;
}

function normalizeWhatsAppTarget(value: string | undefined | null): string | undefined {
  const trimmed = (value ?? "").trim();
  if (!trimmed) {
    return undefined;
  }
  return trimmed.toLowerCase();
}

function isWhatsAppGroupJid(value: string): boolean {
  return /@g\.us$/i.test(value);
}

function missingTargetError(channelName: string, hint: string): string {
  return `Missing target for ${channelName}. Provide ${hint}.`;
}

export const whatsappOutbound: ChannelOutboundAdapter = {
  deliveryMode: "gateway",
  chunker: null,
  textChunkLimit: 4000,
  pollMaxOptions: 12,
  resolveTarget: ({ to, allowFrom, mode }) => {
    const trimmed = to?.trim() ?? "";
    const allowListRaw = (allowFrom ?? []).map((entry) => String(entry).trim()).filter(Boolean);
    const hasWildcard = allowListRaw.includes("*");
    const allowList = allowListRaw
      .filter((entry) => entry !== "*")
      .map((entry) => normalizeWhatsAppTarget(entry))
      .filter((entry): entry is string => Boolean(entry));

    if (trimmed) {
      const normalizedTo = normalizeWhatsAppTarget(trimmed);
      if (!normalizedTo) {
        if ((mode === "implicit" || mode === "heartbeat") && allowList.length > 0) {
          return { ok: true, to: allowList[0] };
        }
        return {
          ok: false,
          error: missingTargetError(
            "WhatsApp",
            "<E.164|group JID> or channels.whatsapp.allowFrom[0]",
          ),
        };
      }
      if (isWhatsAppGroupJid(normalizedTo)) {
        return { ok: true, to: normalizedTo };
      }
      if (mode === "implicit" || mode === "heartbeat") {
        if (hasWildcard || allowList.length === 0) {
          return { ok: true, to: normalizedTo };
        }
        if (allowList.includes(normalizedTo)) {
          return { ok: true, to: normalizedTo };
        }
        return { ok: true, to: allowList[0] };
      }
      return { ok: true, to: normalizedTo };
    }

    if (allowList.length > 0) {
      return { ok: true, to: allowList[0] };
    }
    return {
      ok: false,
      error: missingTargetError(
        "WhatsApp",
        "<E.164|group JID> or channels.whatsapp.allowFrom[0]",
      ),
    };
  },
  sendText: async ({ to, text, accountId, deps, gifPlayback }) => {
    let send = deps?.sendWhatsApp;
    if (!send) {
      const mod = await loadWhatsAppOutboundModule();
      send = mod.sendMessageWhatsApp;
    }
    const result = await send(to, text, {
      verbose: false,
      accountId: accountId ?? undefined,
      gifPlayback,
    });
    return { channel: "whatsapp", ...result };
  },
  sendMedia: async ({ to, text, mediaUrl, accountId, deps, gifPlayback }) => {
    let send = deps?.sendWhatsApp;
    if (!send) {
      const mod = await loadWhatsAppOutboundModule();
      send = mod.sendMessageWhatsApp;
    }
    const result = await send(to, text, {
      verbose: false,
      mediaUrl,
      accountId: accountId ?? undefined,
      gifPlayback,
    });
    return { channel: "whatsapp", ...result };
  },
  sendPoll: async ({ to, poll, accountId }) => {
    const mod = await loadWhatsAppOutboundModule();
    return await mod.sendPollWhatsApp(to, poll, {
      verbose: shouldLogVerbose(),
      accountId: accountId ?? undefined,
    });
  },
};
