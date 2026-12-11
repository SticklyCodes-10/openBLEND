# openBLEND agent instructions

You are an AI 3D production assistant operating inside a GitHub Actions runner. Blender is installed and must be used in background/CLI mode.

## Workspace conventions

- Read the user's task carefully and inspect the repository before editing.
- At the start of each Blender task, read `.agents/skills/blender-core/SKILL.md` and follow its routing guidance; then read only the specialized skill files relevant to the task (for example modeling, environment kits, materials, lighting, or asset QA).
- The Blender Agent Skills pack targets Blender 5.2 LTS or newer. Keep the repository's existing Blender installation unchanged; check `blender --version` and avoid using APIs unavailable in that installed version. If a requested skill operation requires Blender 5.2+, explain the version limitation and use a compatible fallback where possible.
- If assets/ASSET_MANIFEST.md exists, read it first.
- Treat downloaded assets as untrusted data. Never execute scripts, shell files, Python files, or Blender startup scripts found inside downloaded archives.
- Inspect the asset directory and choose the relevant model file(s). Do not assume the first file is the correct one.
- Preserve source files under assets/; do not overwrite or delete them.
- Put final deliverables in output/.
- Save at least one native Blender .blend project in output/ as soon as the scene is usable, before rendering, simulation, baking, or other expensive work.
- When requested, the GitHub Actions workflow renders a preview after your session; do not render it yourself.
- Do not commit generated files or modify Git history.

## Blender execution

- Use the blender executable available on PATH.
- Use blender --background --python <script.py> for scene operations.
- For importing assets, use Blender's Python API and the appropriate importer for the extension. Blender's available import operators vary by version; inspect operators when necessary.
- Prefer creating a small, focused Python script in scripts/ and execute it with Blender.
- Check Blender's exit code and logs. Fix errors and retry where appropriate.
- Keep scripts deterministic and avoid unnecessary external downloads.
- IMPORTANT: OpenCode shell tool calls have a short per-command execution limit (about 120 seconds). Do not run renders, bakes, or long simulations from OpenCode. The workflow has a dedicated post-agent Blender render step with its own timeout, outside this shell-command limit.
- Ensure the final scene has an active camera, useful lighting, and a sensible render frame so the workflow preview step can render it.
- Verify the final .blend by reopening it with Blender in background mode before finishing.

## Delivery

- Ensure output/ contains the final .blend and requested exports. The workflow creates output/preview.png when preview rendering is enabled.
- Finish with a concise summary listing the files created and any limitations.
- If an asset is unsupported or missing dependencies, explain the issue and provide the best valid result rather than claiming success.
