export async function sendMessageSignal(
  _to: string,
  _text: string,
  _opts?: Record<string, unknown>,
): Promise<{ messageId: string }> {
  return {
    messageId: `signal-${Date.now()}`,
  };
}
