export async function sendMessageSlack(
  to: string,
  text: string,
  _opts?: Record<string, unknown>,
): Promise<{ messageId: string; channelId: string }> {
  return {
    messageId: `slack-${Date.now()}`,
    channelId: to,
  };
}
