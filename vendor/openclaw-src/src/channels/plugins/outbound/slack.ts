import type { ChannelOutboundAdapter } from "../types.js";

type SlackSendModule = typeof import("../../../slack/send.js");

let cachedSlackSendModule: SlackSendModule | null = null;

async function loadSlackSendModule(): Promise<SlackSendModule> {
  if (cachedSlackSendModule) {
    return cachedSlackSendModule;
  }
  try {
    cachedSlackSendModule = await import("../../../slack/send.js");
    return cachedSlackSendModule;
  } catch (err) {
    throw new Error(
      `Slack outbound not available in this workspace: ${err instanceof Error ? err.message : String(err)}`,
    );
  }
}

export const slackOutbound: ChannelOutboundAdapter = {
  deliveryMode: "direct",
  chunker: null,
  textChunkLimit: 4000,
  sendText: async ({ to, text, accountId, deps, replyToId, threadId }) => {
    let send = deps?.sendSlack;
    if (!send) {
      const mod = await loadSlackSendModule();
      send = mod.sendMessageSlack;
    }
    // Use threadId fallback so routed tool notifications stay in the Slack thread.
    const threadTs = replyToId ?? (threadId != null ? String(threadId) : undefined);
    const result = await send(to, text, {
      threadTs,
      accountId: accountId ?? undefined,
    });
    return { channel: "slack", ...result };
  },
  sendMedia: async ({ to, text, mediaUrl, accountId, deps, replyToId, threadId }) => {
    let send = deps?.sendSlack;
    if (!send) {
      const mod = await loadSlackSendModule();
      send = mod.sendMessageSlack;
    }
    // Use threadId fallback so routed tool notifications stay in the Slack thread.
    const threadTs = replyToId ?? (threadId != null ? String(threadId) : undefined);
    const result = await send(to, text, {
      mediaUrl,
      threadTs,
      accountId: accountId ?? undefined,
    });
    return { channel: "slack", ...result };
  },
};
