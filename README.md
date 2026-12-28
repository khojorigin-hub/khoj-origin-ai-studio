# KHOJ ORIGIN AI STUDIO V2

A starter cloud-rendering workflow for KHOJ ORIGIN. It creates:
- 1 landscape documentary (1920x1080, 24 fps)
- 3–5 vertical Shorts (1080x1920)
- Hindi or English neural TTS
- branded title-card visuals and a production manifest

## Important honest limitations
This V2 is a **cloud-rendering MVP**, not a fully autonomous cinematic video factory.
The current renderer uses original branded graphic scene cards, not real stock footage or generative AI video.
AI script/Shorts generation uses the optional Groq API and is subject to its model access, quota and terms.
Edge TTS is an online service and is not guaranteed unlimited or permanently free.
Without `GROQ_API_KEY`, provide a researched narration script in the workflow input; Shorts are then extracted as excerpts and are less editorially refined.
Review facts, copyright, narration and final output before publishing. This workflow does not upload or publish to YouTube yet.

## GitHub setup
1. Create a **new public repository** named `khoj-origin-ai-studio`. Do not use or overwrite your ANASEXE or ApnaBazar repositories.
2. Upload the contents of this folder to the new repository (including `.github/workflows/cloud-production.yml`).
3. In GitHub repository: Settings → Secrets and variables → Actions → New repository secret.
4. Add `GROQ_API_KEY` if you want AI script and dedicated Shorts generation. Never put API keys in source files or workflow inputs.
5. Open Actions → KHOJ ORIGIN Cloud Production → Run workflow.
6. Enter topic, language, duration and Shorts count. If no Groq key, paste a researched script of sufficient length.
7. Download the artifact named `khoj-origin-...` after the run completes. It contains `output/videos`, `output/shorts` and `output/manifest.json`.

## Cost and privacy
- Public GitHub repositories can use standard GitHub-hosted Actions runners under GitHub's published free-use policy; quotas and policy can change.
- A public repository exposes source code. Never commit credentials, OAuth tokens, private scripts or personal files.
- GitHub Actions is an on-demand, temporary runner, **not an always-on server**. Runs may take time and scheduled workflows are not guaranteed to start at an exact minute.
- No cloud hosting setup can guarantee every third-party AI/TTS service is free forever or card-free in every account/region.
- Artifacts are retained for 7 days by this workflow; download them before expiry.

## Local Windows starter
The earlier local dashboard remains included. For the GitHub cloud path, use the Actions workflow above.
