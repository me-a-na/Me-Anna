export async function sendMessageTelegram(
  to: string,
  _text: string,
  _opts?: Record<string, unknown>,
): Promise<{ messageId: string; chatId: string }> {
  return {
    messageId: `telegram-${Date.now()}`,
    chatId: to,
  };
}
