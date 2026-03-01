import type { ChannelOutboundAdapter } from "../types.js";
import { resolveChannelMediaMaxBytes } from "../media-limits.js";

type SignalSendModule = typeof import("../../../signal/send.js");

let cachedSignalSendModule: SignalSendModule | null = null;

async function loadSignalSendModule(): Promise<SignalSendModule> {
  if (cachedSignalSendModule) {
    return cachedSignalSendModule;
  }
  try {
    cachedSignalSendModule = await import("../../../signal/send.js");
    return cachedSignalSendModule;
  } catch (err) {
    throw new Error(
      `Signal outbound not available in this workspace: ${err instanceof Error ? err.message : String(err)}`,
    );
  }
}

export const signalOutbound: ChannelOutboundAdapter = {
  deliveryMode: "direct",
  chunker: null,
  textChunkLimit: 4000,
  sendText: async ({ cfg, to, text, accountId, deps }) => {
    let send = deps?.sendSignal;
    if (!send) {
      const mod = await loadSignalSendModule();
      send = mod.sendMessageSignal;
    }
    const maxBytes = resolveChannelMediaMaxBytes({
      cfg,
      resolveChannelLimitMb: ({ cfg, accountId }) =>
        cfg.channels?.signal?.accounts?.[accountId]?.mediaMaxMb ?? cfg.channels?.signal?.mediaMaxMb,
      accountId,
    });
    const result = await send(to, text, {
      maxBytes,
      accountId: accountId ?? undefined,
    });
    return { channel: "signal", ...result };
  },
  sendMedia: async ({ cfg, to, text, mediaUrl, accountId, deps }) => {
    let send = deps?.sendSignal;
    if (!send) {
      const mod = await loadSignalSendModule();
      send = mod.sendMessageSignal;
    }
    const maxBytes = resolveChannelMediaMaxBytes({
      cfg,
      resolveChannelLimitMb: ({ cfg, accountId }) =>
        cfg.channels?.signal?.accounts?.[accountId]?.mediaMaxMb ?? cfg.channels?.signal?.mediaMaxMb,
      accountId,
    });
    const result = await send(to, text, {
      mediaUrl,
      maxBytes,
      accountId: accountId ?? undefined,
    });
    return { channel: "signal", ...result };
  },
};
