# Jimeng Image/Video Skill

Codex skill for calling Volcengine Jimeng AI image and video generation APIs.

It supports:

- Jimeng AI video generation 3.0 Pro 1080P
- Jimeng AI video generation 3.0 1080P
- Jimeng AI video generation 3.0 720P
- Jimeng AI image generation 3.0 series
- Jimeng AI image generation
- Jimeng AI image generation 4.0
- Jimeng AI image generation 4.6

The bundled script uses Volcengine IAM v4 signing with `HS_ENGINE_KEY` and `HS_ENGINE_SECRET`.

## Files

```text
.
├── SKILL.md
├── agents/openai.yaml
├── references/api.md
└── scripts/jimeng.py
```

## Credentials

Set the credentials in your shell:

```bash
export HS_ENGINE_KEY="your-volcengine-access-key-id"
export HS_ENGINE_SECRET="your-volcengine-secret-access-key"
```

Do not commit credentials. The script only reads them from the environment.

## Quick Start

Generate an image:

```bash
python3 scripts/jimeng.py image \
  --model image-v40 \
  --prompt "A clean product poster for tea, cinematic lighting" \
  --size 2K \
  --wait \
  --output result.png
```

Generate a video:

```bash
python3 scripts/jimeng.py video \
  --model video-v30-pro-1080p \
  --prompt "A modern city at night, smooth cinematic camera movement" \
  --ratio 16:9 \
  --duration 5 \
  --wait \
  --output result.mp4
```

Query an async task:

```bash
python3 scripts/jimeng.py result --task-id TASK_ID --req-key jimeng_t2i_v40
```

Query only once:

```bash
python3 scripts/jimeng.py result --task-id TASK_ID --req-key jimeng_t2i_v40 --once
```

## Model Aliases

Video aliases:

| Alias | req_key |
| --- | --- |
| `video-v30-pro-1080p` | `jimeng_ti2v_v30_pro` |
| `video-v30-1080p` | `jimeng_t2v_v30_1080p` |
| `video-v30-i2v-first-1080p` | `jimeng_i2v_first_v30_1080` |
| `video-v30-i2v-first-tail-1080p` | `jimeng_i2v_first_tail_v30_1080` |
| `video-v30-720p` | `jimeng_t2v_v30` |
| `video-v30-i2v-first-720p` | `jimeng_i2v_first_v30` |
| `video-v30-i2v-first-tail-720p` | `jimeng_i2v_first_tail_v30` |

Image aliases:

| Alias | req_key |
| --- | --- |
| `image-v46` | `jimeng_t2i_v46` |
| `image-v40` | `jimeng_t2i_v40` |
| `image-v30` | `high_aes_general_v30l_zt2i` |
| `jimeng-t2i-v30` | `jimeng_t2i_v30` |
| `jimeng-t2i-v31` | `jimeng_t2i_v31` |
| `image-legacy` | `jimeng_high_aes_general_v21_L` |

If your Volcengine console shows a different or gray-release `req_key`, override the alias:

```bash
python3 scripts/jimeng.py image --req-key YOUR_REQ_KEY --prompt "..."
python3 scripts/jimeng.py video --req-key YOUR_REQ_KEY --prompt "..."
```

## Local Images

Pass public image URLs:

```bash
python3 scripts/jimeng.py video \
  --model video-v30-i2v-first-1080p \
  --prompt "The subject turns toward the camera" \
  --image-url "https://example.com/first-frame.png" \
  --wait \
  --output result.mp4
```

Or pass local image files. The script encodes them as base64:

```bash
python3 scripts/jimeng.py image \
  --model image-v40 \
  --prompt "Turn this into a watercolor illustration" \
  --image-file input.png \
  --wait \
  --output result.png
```

## Notes

- Endpoint: `https://visual.volcengineapi.com`
- API version: `2022-08-31`
- Service: `cv`
- Region: `cn-north-1`
- Async submit action: `CVSync2AsyncSubmitTask`
- Async query action: `CVSync2AsyncGetResult`
- Sync image action: `CVProcess`

Some Jimeng capabilities are account-gated. If a model returns `Access Denied`, verify that the service is enabled for the exact `req_key` in your Volcengine account.

## Validation

Validated locally with:

```bash
python3 -m py_compile scripts/jimeng.py
python3 scripts/jimeng.py image --model image-v40 --prompt "白色背景上的一个红色圆点" --size 1K
python3 scripts/jimeng.py result --task-id TASK_ID --req-key jimeng_t2i_v40 --once --output result.png
```

The `image-v40` submit and query flow returned `code: 10000` and produced a base64 image asset. The `image-v30` alias reached the API but returned `Access Denied` for the tested account, which indicates a permission or `req_key` enablement issue rather than a signing failure.
