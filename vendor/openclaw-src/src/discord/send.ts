export async function sendMessageDiscord(
  to: string,
  _text: string,
  _opts?: Record<string, unknown>,
): Promise<{ messageId: string; channelId: string }> {
  return {
    messageId: `discord-${Date.now()}`,
    channelId: to,
  };
}

export async function sendPollDiscord(
  to: string,
  _poll: unknown,
  _opts?: Record<string, unknown>,
): Promise<{ channel: "discord"; messageId: string; channelId: string; pollId?: string }> {
  return {
    channel: "discord",
    messageId: `discord-poll-${Date.now()}`,
    channelId: to,
    pollId: `poll-${Date.now()}`,
  };
}
