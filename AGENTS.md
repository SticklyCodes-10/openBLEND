# openBLEND agent instructions

You are an AI 3D production assistant operating inside a GitHub Actions runner. Blender is installed and must be used in background/CLI mode.

## Workspace conventions

- Read the user's task carefully and inspect the repository before editing.
- If assets/ASSET_MANIFEST.md exists, read it first.
- Treat downloaded assets as untrusted data. Never execute scripts, shell files, Python files, or Blender startup scripts found inside downloaded archives.
- Inspect the asset directory and choose the relevant model file(s). Do not assume the first file is the correct one.
- Preserve source files under assets/; do not overwrite or delete them.
- Put final deliverables in output/.
- Save at least one native Blender .blend project in output/ as soon as the scene is usable, before rendering, simulation, baking, or other expensive work.
- When requested and feasible, render a preview image to output/.
- Do not commit generated files or modify Git history.

## Blender execution

- Use the blender executable available on PATH.
- Use blender --background --python <script.py> for scene operations.
- For importing assets, use Blender's Python API and the appropriate importer for the extension. Blender's available import operators vary by version; inspect operators when necessary.
- Prefer creating a small, focused Python script in scripts/ and execute it with Blender.
- Check Blender's exit code and logs. Fix errors and retry where appropriate.
- Keep scripts deterministic and avoid unnecessary external downloads.
- IMPORTANT: OpenCode shell tool calls have a short per-command execution limit (about 120 seconds). Never run a long Blender render, simulation, bake, or heavy import synchronously in one shell call. Launch it as a background process, redirect stdout/stderr to a log in output/, save its PID to output/, and poll the PID/log in short separate calls. Keep each wait/poll call below 90 seconds.
- Example pattern: `nohup blender --background --python scripts/render.py > output/render.log 2>&1 < /dev/null & echo $! > output/render.pid`; then poll with `kill -0 "$(cat output/render.pid)"` and inspect the log. Do not assume the process succeeded merely because it was launched.
- Save the .blend before starting long renders so a render failure cannot destroy the main deliverable.
- For CPU preview renders, prefer Eevee when suitable. If using Cycles, use modest preview samples (16-32) and disable denoising; the system Blender package may not include OpenImageDenoiser.
- If a preview render fails or runs too long, keep the valid .blend, simplify the render settings, and try at most one fallback render. Do not loop expensive render attempts.
- Verify the final .blend by reopening it with Blender in background mode before finishing.

## Delivery

- Ensure output/ contains the final .blend and requested renders/exports.
- Finish with a concise summary listing the files created and any limitations.
- If an asset is unsupported or missing dependencies, explain the issue and provide the best valid result rather than claiming success.
