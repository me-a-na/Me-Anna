export async function sendMessageIMessage(
  _to: string,
  _text: string,
  _opts?: Record<string, unknown>,
): Promise<{ messageId: string }> {
  return {
    messageId: `imessage-${Date.now()}`,
  };
}
