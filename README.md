# openBLEND

AI-assisted Blender automation using GitHub Actions, OpenCode, and Blender's headless CLI.

## What it does

Run **Actions → AI Blender Builder → Run workflow** and provide:

- A natural-language task prompt.
- An OpenCode model ID (for example, `opencode/big-pickle`).
- An optional URL to a 3D asset or ZIP archive.

The workflow installs Blender CLI and OpenCode, safely downloads and stages an optional asset, runs OpenCode, validates generated Blender files, and uploads `output/` as a workflow artifact.

## Setup

1. Create an OpenCode Console API key from your OpenCode account.
2. In this repository, open **Settings → Secrets and variables → Actions → New repository secret**.
3. Add the key as `OPENCODE_API_KEY`. No OpenRouter account or key is used.
4. Open **Actions → AI Blender Builder → Run workflow**.
5. Enter your prompt and the exact model ID shown by `opencode models`. The default is `opencode/big-pickle`; free model availability and names can change.
6. Optionally provide a direct HTTPS/HTTP URL to a model file or ZIP.

The workflow checks that the selected model is available to the authenticated OpenCode account before starting. Run `opencode models` in an authenticated OpenCode CLI environment to see current IDs. OpenCode free models are provided through its own provider and may have usage limits or changing availability.

## Asset handling

Supported direct model extensions: `.blend`, `.fbx`, `.obj`, `.glb`, `.gltf`, `.stl`, `.usd`, `.usdz`, `.ply`, and `.dae`.

ZIP files are extracted to `assets/<archive-name>/`. Extraction rejects path traversal and symlinks, and downloads/extraction are size-limited. The asset inventory is written to `assets/ASSET_MANIFEST.md` for OpenCode to inspect.

The workflow only supports direct downloadable URLs; a web page that requires login, cookies, JavaScript, or a manual download is not a direct asset URL.

## Project conventions

- Put source project files in the repository.
- Downloaded assets are staged under `assets/`.
- Ask OpenCode to save final `.blend` files and renders under `output/`.
- The run uploads `output/` even if the agent fails, to help with debugging.

## Security and costs

OpenCode can execute shell commands and edit files in the checked-out workspace. Only run prompts and asset URLs you trust. The `OPENCODE_API_KEY` is available to the OpenCode process during the job; do not expose unrelated secrets to untrusted prompts. Free model usage may be rate-limited or availability may change. GitHub-hosted runners are CPU-based; large scenes and heavy rendering may need a self-hosted machine with more RAM or a GPU.

Downloaded archives are treated as untrusted input. The asset preparer blocks local/private-network URLs, validates redirects, and limits archive size and extracted file size. Blender itself may still encounter malformed or resource-intensive model files.

## Outputs

The `blender-output` Actions artifact contains the generated files in `output/` plus the agent log.
