import type { ChannelOutboundAdapter } from "../types.js";
import { resolveChannelMediaMaxBytes } from "../media-limits.js";

type IMessageSendModule = typeof import("../../../imessage/send.js");

let cachedIMessageSendModule: IMessageSendModule | null = null;

async function loadIMessageSendModule(): Promise<IMessageSendModule> {
  if (cachedIMessageSendModule) {
    return cachedIMessageSendModule;
  }
  try {
    cachedIMessageSendModule = await import("../../../imessage/send.js");
    return cachedIMessageSendModule;
  } catch (err) {
    throw new Error(
      `iMessage outbound not available in this workspace: ${err instanceof Error ? err.message : String(err)}`,
    );
  }
}

export const imessageOutbound: ChannelOutboundAdapter = {
  deliveryMode: "direct",
  chunker: null,
  textChunkLimit: 4000,
  sendText: async ({ cfg, to, text, accountId, deps }) => {
    let send = deps?.sendIMessage;
    if (!send) {
      const mod = await loadIMessageSendModule();
      send = mod.sendMessageIMessage;
    }
    const maxBytes = resolveChannelMediaMaxBytes({
      cfg,
      resolveChannelLimitMb: ({ cfg, accountId }) =>
        cfg.channels?.imessage?.accounts?.[accountId]?.mediaMaxMb ??
        cfg.channels?.imessage?.mediaMaxMb,
      accountId,
    });
    const result = await send(to, text, {
      maxBytes,
      accountId: accountId ?? undefined,
    });
    return { channel: "imessage", ...result };
  },
  sendMedia: async ({ cfg, to, text, mediaUrl, accountId, deps }) => {
    let send = deps?.sendIMessage;
    if (!send) {
      const mod = await loadIMessageSendModule();
      send = mod.sendMessageIMessage;
    }
    const maxBytes = resolveChannelMediaMaxBytes({
      cfg,
      resolveChannelLimitMb: ({ cfg, accountId }) =>
        cfg.channels?.imessage?.accounts?.[accountId]?.mediaMaxMb ??
        cfg.channels?.imessage?.mediaMaxMb,
      accountId,
    });
    const result = await send(to, text, {
      mediaUrl,
      maxBytes,
      accountId: accountId ?? undefined,
    });
    return { channel: "imessage", ...result };
  },
};
