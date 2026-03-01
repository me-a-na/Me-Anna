export async function sendMessageWhatsApp(
  to: string,
  _text: string,
  _opts?: Record<string, unknown>,
): Promise<{ messageId: string; toJid: string }> {
  return {
    messageId: `wa-${Date.now()}`,
    toJid: to,
  };
}

export async function sendPollWhatsApp(
  to: string,
  _poll: unknown,
  _opts?: Record<string, unknown>,
): Promise<{ channel: "whatsapp"; messageId: string; toJid: string; pollId?: string }> {
  return {
    channel: "whatsapp",
    messageId: `wa-poll-${Date.now()}`,
    toJid: to,
    pollId: `poll-${Date.now()}`,
  };
}
