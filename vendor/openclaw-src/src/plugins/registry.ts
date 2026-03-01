import type { ChannelPlugin } from "../channels/plugins/types.js";

export type PluginRecord = {
  id: string;
  [key: string]: unknown;
};

export type PluginChannelRegistration = {
  pluginId: string;
  plugin: ChannelPlugin;
  source: string;
  dock?: unknown;
};

export type PluginRegistry = {
  plugins: PluginRecord[];
  tools: unknown[];
  hooks: unknown[];
  typedHooks: unknown[];
  channels: PluginChannelRegistration[];
  providers: unknown[];
  gatewayHandlers: Record<string, unknown>;
  httpHandlers: unknown[];
  httpRoutes: unknown[];
  cliRegistrars: unknown[];
  services: unknown[];
  commands: unknown[];
  diagnostics: unknown[];
};

export function createEmptyPluginRegistry(): PluginRegistry {
  return {
    plugins: [],
    tools: [],
    hooks: [],
    typedHooks: [],
    channels: [],
    providers: [],
    gatewayHandlers: {},
    httpHandlers: [],
    httpRoutes: [],
    cliRegistrars: [],
    services: [],
    commands: [],
    diagnostics: [],
  };
}
