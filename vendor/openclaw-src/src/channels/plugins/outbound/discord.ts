import type { ChannelOutboundAdapter } from "../types.js";

type DiscordSendModule = typeof import("../../../discord/send.js");

let cachedDiscordSendModule: DiscordSendModule | null = null;

async function loadDiscordSendModule(): Promise<DiscordSendModule> {
  if (cachedDiscordSendModule) {
    return cachedDiscordSendModule;
  }
  try {
    cachedDiscordSendModule = await import("../../../discord/send.js");
    return cachedDiscordSendModule;
  } catch (err) {
    throw new Error(
      `Discord outbound not available in this workspace: ${err instanceof Error ? err.message : String(err)}`,
    );
  }
}

export const discordOutbound: ChannelOutboundAdapter = {
  deliveryMode: "direct",
  chunker: null,
  textChunkLimit: 2000,
  pollMaxOptions: 10,
  sendText: async ({ to, text, accountId, deps, replyToId }) => {
    const module = await loadDiscordSendModule();
    const send = deps?.sendDiscord ?? module.sendMessageDiscord;
    const result = await send(to, text, {
      verbose: false,
      replyTo: replyToId ?? undefined,
      accountId: accountId ?? undefined,
    });
    return { channel: "discord", ...result };
  },
  sendMedia: async ({ to, text, mediaUrl, accountId, deps, replyToId }) => {
    const module = await loadDiscordSendModule();
    const send = deps?.sendDiscord ?? module.sendMessageDiscord;
    const result = await send(to, text, {
      verbose: false,
      mediaUrl,
      replyTo: replyToId ?? undefined,
      accountId: accountId ?? undefined,
    });
    return { channel: "discord", ...result };
  },
  sendPoll: async ({ to, poll, accountId }) => {
    const module = await loadDiscordSendModule();
    return await module.sendPollDiscord(to, poll, {
      accountId: accountId ?? undefined,
    });
  },
};
