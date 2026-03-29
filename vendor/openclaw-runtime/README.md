# Workspace-Pinned OpenClaw Runtime

This directory pins the exact OpenClaw package version used by the ME-ANNA fastlane gateway.

- Do not edit `node_modules` manually.
- Recreate the runtime with `npm install` in this directory.
- The fastlane wrapper prefers this local runtime over the global npm install.
