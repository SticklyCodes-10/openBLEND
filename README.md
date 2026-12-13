# openBLEND

AI-assisted Blender automation using GitHub Actions, OpenCode, and Blender's headless CLI.

## What it does

Run **Actions → AI Blender Builder → Run workflow** and provide:

- A natural-language task prompt.
- An OpenCode model ID (for example, `opencode/big-pickle`).
- An optional URL to a 3D asset or ZIP archive.
- An optional direct HTTPS URL to a visual reference image (PNG, JPEG, GIF, or WebP; up to 20 MiB).

The workflow installs Blender CLI and OpenCode, safely downloads and stages an optional asset, scans the entire `assets/` directory, gives OpenCode an inventory of every asset, attaches supported images for visual understanding, validates generated Blender files, and uploads `output/` as a workflow artifact.

## Setup

1. Open **Actions → AI Blender Builder → Run workflow**. No API-key secret is required for OpenCode-hosted free models.
2. Enter your prompt and the exact model ID shown by `opencode models`. The default is `opencode/big-pickle`; free model availability and names can change.
3. Optionally provide a direct HTTPS/HTTP URL to a model file or ZIP.
4. Optionally provide a direct HTTPS URL in **Reference image URL**. The workflow downloads it to `assets/reference_images/` and attaches it to the OpenCode request with `--file`, so an image-capable model can inspect it directly. The image is limited to 20 MiB and must be PNG, JPEG, GIF, or WebP.

**Important:** choose a model that supports image input. OpenCode can attach the image, but the selected model/provider must accept image inputs. GitHub's manual workflow form accepts a URL rather than a local file upload, so use a direct image URL that does not require login, cookies, or a browser session.

The workflow checks that the selected model ID is known to the OpenCode CLI before starting. OpenCode-hosted free models run without adding an `OPENCODE_API_KEY` GitHub secret, though availability, rate limits, and model names can change.

The workflow installs the official **Blender 5.2.5 LTS** Linux binary (with its SHA-256 checksum verified) and makes it available as the normal `blender` command on PATH. This meets the Blender 5.2+ requirement of the [EL4CTEO Blender Agent Skills](https://github.com/EL4CTEO/blender-skills), which are installed into the project for OpenCode. The skills cover modeling, environments, materials, lighting, rigging, rendering, export, and asset QA. The workflow still uses the same background/CLI Blender interface; it does not change the OpenCode installation.

OpenCode's shell default timeout is raised to 60 minutes with `OPENCODE_EXPERIMENTAL_BASH_DEFAULT_TIMEOUT_MS`. Preview rendering remains a separate GitHub Actions step, outside OpenCode's shell tool.

## Asset handling

Supported direct model extensions: `.blend`, `.fbx`, `.obj`, `.glb`, `.gltf`, `.stl`, `.usd`, `.usdz`, `.ply`, and `.dae`.

ZIP files are extracted to `assets/<archive-name>/`. Extraction rejects path traversal and symlinks, and downloads/extraction are size-limited. The asset inventory is written to `assets/ASSET_MANIFEST.md` for OpenCode to inspect.

The workflow automatically scans every file under `assets/` on each run, including nested folders. It creates/refreshes `assets/ASSET_MANIFEST.md` with the complete inventory and attaches supported image files to OpenCode (subject to per-image and total attachment limits). Other files remain available in the checked-out workspace for OpenCode to inspect and import. The optional URL inputs remain available for extra downloads; a URL failure does not block use of files already committed under `assets/`.

The asset scanner recognizes common image, texture, 3D model, archive, audio, document, font, and data formats. OpenCode should import relevant 3D assets into Blender and use relevant textures/documents based on the task prompt; it must not blindly import unrelated files or modify the source assets.

## Project conventions

- Put source project files in the repository.
- Downloaded assets are staged under `assets/`.
- Put any number of references, textures, models, documents, audio, and other source files anywhere under `assets/`; nested folders are scanned automatically.
- Supported image files in `assets/` are attached to OpenCode as visual context; other assets remain available at their paths and are listed in `assets/ASSET_MANIFEST.md`.
- Ask OpenCode to save final `.blend` files and renders under `output/`.
- The run uploads `output/` even if the agent fails, to help with debugging.

## Security and costs

OpenCode can execute shell commands and edit files in the checked-out workspace. Only run prompts and asset URLs you trust. No OpenCode API-key secret is passed to the agent. Free model usage may be rate-limited or availability may change. GitHub-hosted runners are CPU-based; large scenes and heavy rendering may need a self-hosted machine with more RAM or a GPU.

Downloaded archives are treated as untrusted input. The asset preparer blocks local/private-network URLs, validates redirects, and limits archive size and extracted file size. Blender itself may still encounter malformed or resource-intensive model files.

## Outputs

The `blender-output` Actions artifact contains the generated files in `output/` plus the agent log.
