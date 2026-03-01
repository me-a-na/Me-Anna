import type { ReplyPayload } from "../../auto-reply/types.js";
import { loadChannelOutboundAdapter } from "../../channels/plugins/outbound/load.js";
import type {
  ChannelOutboundAdapter,
  ChannelOutboundContext,
} from "../../channels/plugins/types.js";
import type { OpenClawConfig } from "../../config/config.js";

export type OutboundSendDeps = {
  sendWhatsApp?: (to: string, text: string, opts?: Record<string, unknown>) => Promise<any>;
  sendTelegram?: (to: string, text: string, opts?: Record<string, unknown>) => Promise<any>;
  sendDiscord?: (to: string, text: string, opts?: Record<string, unknown>) => Promise<any>;
  sendSlack?: (to: string, text: string, opts?: Record<string, unknown>) => Promise<any>;
  sendSignal?: (to: string, text: string, opts?: Record<string, unknown>) => Promise<any>;
  sendIMessage?: (to: string, text: string, opts?: Record<string, unknown>) => Promise<any>;
  sendMatrix?: (to: string, text: string, opts?: Record<string, unknown>) => Promise<any>;
  sendMSTeams?: (to: string, text: string, opts?: Record<string, unknown>) => Promise<any>;
};

export type OutboundDeliveryResult = {
  channel: string;
  messageId: string;
  chatId?: string;
  channelId?: string;
  roomId?: string;
  conversationId?: string;
  timestamp?: number;
  toJid?: string;
  pollId?: string;
  meta?: Record<string, unknown>;
};

export type DeliverOutboundPayloadsParams = {
  cfg: OpenClawConfig;
  channel: string;
  to: string;
  accountId?: string;
  payloads: ReplyPayload[];
  replyToId?: string | null;
  threadId?: string | number | null;
  deps?: OutboundSendDeps;
  gifPlayback?: boolean;
  abortSignal?: AbortSignal;
  bestEffort?: boolean;
  onError?: (err: unknown, payload: NormalizedOutboundPayload) => void;
  onPayload?: (payload: NormalizedOutboundPayload) => void;
  mirror?: {
    sessionKey: string;
    agentId?: string;
    text?: string;
    mediaUrls?: string[];
  };
};

export type NormalizedOutboundPayload = {
  text: string;
  mediaUrls: string[];
  channelData?: ReplyPayload["channelData"];
};

export function normalizeOutboundPayloads(payloads: ReplyPayload[]): NormalizedOutboundPayload[] {
  return payloads.map((payload) => ({
    text: payload.text ?? "",
    mediaUrls: payload.mediaUrls?.length
      ? payload.mediaUrls.filter(Boolean)
      : payload.mediaUrl
        ? [payload.mediaUrl]
        : [],
    channelData: payload.channelData,
  }));
}

function throwIfAborted(signal?: AbortSignal) {
  if (!signal?.aborted) {
    return;
  }
  const err = new Error("aborted");
  err.name = "AbortError";
  throw err;
}

function resolveText(payload: ReplyPayload): string {
  return typeof payload.text === "string" ? payload.text : "";
}

function resolveMediaUrls(payload: ReplyPayload): string[] {
  if (Array.isArray(payload.mediaUrls) && payload.mediaUrls.length > 0) {
    return payload.mediaUrls.filter((entry): entry is string => Boolean(entry));
  }
  if (typeof payload.mediaUrl === "string" && payload.mediaUrl) {
    return [payload.mediaUrl];
  }
  return [];
}

function buildBaseCtx(params: {
  cfg: OpenClawConfig;
  to: string;
  accountId?: string;
  replyToId?: string | null;
  threadId?: string | number | null;
  deps?: OutboundSendDeps;
  gifPlayback?: boolean;
}): Omit<ChannelOutboundContext, "text" | "mediaUrl"> {
  return {
    cfg: params.cfg,
    to: params.to,
    accountId: params.accountId,
    replyToId: params.replyToId,
    threadId: params.threadId,
    deps: params.deps,
    gifPlayback: params.gifPlayback,
  };
}

async function requireOutboundAdapter(channel: string): Promise<ChannelOutboundAdapter> {
  const outbound = await loadChannelOutboundAdapter(channel);
  if (!outbound) {
    throw new Error(`Outbound not configured for channel: ${channel}`);
  }
  return outbound;
}

function toDeliveryResult(
  channel: string,
  result: OutboundDeliveryResult | Record<string, unknown> | null | undefined,
): OutboundDeliveryResult {
  const messageId =
    typeof result?.messageId === "string" && result.messageId
      ? result.messageId
      : typeof result?.id === "string" && result.id
        ? result.id
        : "unknown";
  return {
    channel,
    ...(result ?? {}),
    messageId,
  } as OutboundDeliveryResult;
}

export async function deliverOutboundPayloads(
  params: DeliverOutboundPayloadsParams,
): Promise<OutboundDeliveryResult[]> {
  const outbound = await requireOutboundAdapter(params.channel);
  const results: OutboundDeliveryResult[] = [];

  for (const payload of params.payloads) {
    const payloadSummary: NormalizedOutboundPayload = {
      text: resolveText(payload),
      mediaUrls: resolveMediaUrls(payload),
      channelData: payload.channelData,
    };

    try {
      throwIfAborted(params.abortSignal);
      params.onPayload?.(payloadSummary);

      const replyToId = payload.replyToId ?? params.replyToId ?? undefined;
      const threadId = params.threadId ?? undefined;
      const baseCtx = buildBaseCtx({
        cfg: params.cfg,
        to: params.to,
        accountId: params.accountId,
        replyToId,
        threadId,
        deps: params.deps,
        gifPlayback: params.gifPlayback,
      });

      if (outbound.sendPayload && payload.channelData) {
        const delivery = await outbound.sendPayload({
          ...baseCtx,
          text: payloadSummary.text,
          mediaUrl: payloadSummary.mediaUrls[0],
          payload,
        });
        results.push(toDeliveryResult(params.channel, delivery));
        continue;
      }

      if (payloadSummary.mediaUrls.length === 0) {
        if (!outbound.sendText) {
          throw new Error(`Outbound sendText not configured for channel: ${params.channel}`);
        }
        const delivery = await outbound.sendText({
          ...baseCtx,
          text: payloadSummary.text,
        });
        results.push(toDeliveryResult(params.channel, delivery));
        continue;
      }

      if (!outbound.sendMedia) {
        throw new Error(`Outbound sendMedia not configured for channel: ${params.channel}`);
      }

      let first = true;
      for (const mediaUrl of payloadSummary.mediaUrls) {
        throwIfAborted(params.abortSignal);
        const caption = first ? payloadSummary.text : "";
        first = false;
        const delivery = await outbound.sendMedia({
          ...baseCtx,
          text: caption,
          mediaUrl,
        });
        results.push(toDeliveryResult(params.channel, delivery));
      }
    } catch (err) {
      if (!params.bestEffort) {
        throw err;
      }
      params.onError?.(err, payloadSummary);
    }
  }

  return results;
}
