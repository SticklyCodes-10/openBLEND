# openBLEND

AI-assisted Blender automation using GitHub Actions, OpenCode, and Blender's headless CLI.

## What it does

Run **Actions → AI Blender Builder → Run workflow** and provide:

- A natural-language task prompt.
- An OpenCode model identifier (provider/model).
- An optional URL to a 3D asset or ZIP archive.

The workflow checks out the repository, installs Blender CLI and OpenCode, safely downloads and stages an optional asset, runs OpenCode against the project, validates generated Blender files, and uploads `output/` as a workflow artifact.

## Setup

1. Open **Settings → Secrets and variables → Actions → New repository secret**.
2. Add `OPENROUTER_API_KEY` with an OpenRouter API key.
3. Open **Actions → AI Blender Builder → Run workflow**.
4. Enter a prompt and model. The default model is `openrouter/anthropic/claude-sonnet-4.5`.
5. Optionally provide a direct HTTPS/HTTP URL to a model file or ZIP.

OpenCode model identifiers use the `provider/model` format. The workflow currently configures the OpenRouter provider through `OPENROUTER_API_KEY`. Change the secret and provider setup in the workflow if you use another provider.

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

OpenCode can execute shell commands and edit files in the checked-out workspace. Only run prompts and asset URLs you trust. Do not put unrelated secrets in the repository or expose privileged credentials to untrusted prompts. The model API key is available to the OpenCode process during the job. GitHub-hosted runners are CPU-based; large scenes and heavy rendering may need a self-hosted machine with more RAM or a GPU.

Downloaded archives are treated as untrusted input. The asset preparer blocks local/private-network URLs, validates redirects, and limits archive size and extracted file size. Blender itself may still encounter malformed or resource-intensive model files.

## Outputs

The `blender-output` Actions artifact contains the generated files in `output/` plus the agent log.