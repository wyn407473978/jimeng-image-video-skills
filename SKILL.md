---
name: jimeng-image-video
description: Generate images and videos with Volcengine Jimeng AI models, including video generation 3.0 Pro 1080P, video generation 3.0 1080P/720P, image generation 3.0 series, image generation, image generation 4.0, and image generation 4.6. Use when the user asks to create, submit, poll, troubleshoot, or integrate Jimeng/即梦 AI image or video generation through HS_ENGINE_KEY and HS_ENGINE_SECRET.
---

# Jimeng Image/Video

Use this skill to call Volcengine Jimeng AI image and video generation APIs.

## Credentials

Read credentials from environment variables:

- `HS_ENGINE_KEY`: Volcengine Access Key ID
- `HS_ENGINE_SECRET`: Volcengine Secret Access Key

Never print or persist these values.

## Quick Start

Use the bundled script whenever possible:

```bash
python3 scripts/jimeng.py image --model image-v40 --prompt "A clean product poster for tea, cinematic lighting" --size 2K --output result.png
python3 scripts/jimeng.py video --model video-v30-pro-1080p --prompt "A modern city at night, smooth cinematic camera movement" --ratio 16:9 --duration 5 --output result.mp4
python3 scripts/jimeng.py result --task-id TASK_ID
```

For non-default or newly released backend keys, override the model mapping:

```bash
python3 scripts/jimeng.py image --req-key jimeng_t2i_v40 --prompt "..."
python3 scripts/jimeng.py video --req-key jimeng_t2v_v30_1080p --prompt "..."
```

## Workflow

1. Choose image or video mode from the user request.
2. Prefer a named `--model` alias from `references/api.md`.
3. Pass image URLs with `--image-url`; pass local input images with `--image-file` so the script base64-encodes them.
4. Use `--wait` for async jobs unless the user only wants submission.
5. Use `--output` when the user wants a local file; generated URLs are time-limited, so download promptly.
6. If the API returns a task id but no final asset, poll with `python3 scripts/jimeng.py result --task-id TASK_ID`.

## Notes

- Video generation is async through `CVSync2AsyncSubmitTask` and `CVSync2AsyncGetResult`.
- Some image models are sync (`CVProcess`) while newer models may be async. The script picks the expected Action from the alias and can be overridden with `--action`.
- Read `references/api.md` when you need model aliases, request fields, limits, or troubleshooting details.
