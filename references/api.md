# Jimeng API Reference

## Endpoint and Signing

- Endpoint: `https://visual.volcengineapi.com`
- API version: `2022-08-31`
- Service: `cv`
- Region: `cn-north-1`
- Signing: Volcengine IAM v4 HMAC-SHA256 with `content-type`, `host`, `x-content-sha256`, and `x-date`.

Common query Actions:

- `CVProcess`: synchronous image generation.
- `CVSync2AsyncSubmitTask`: submit async image/video generation task.
- `CVSync2AsyncGetResult`: query async task result.

## Model Aliases

Video:

| Alias | req_key | Default action | Notes |
| --- | --- | --- | --- |
| `video-v30-pro-1080p` | `jimeng_ti2v_v30_pro` | `CVSync2AsyncSubmitTask` | Jimeng video 3.0 Pro, 1080P, text-to-video and first-frame image-to-video. |
| `video-v30-1080p` | `jimeng_t2v_v30_1080p` | `CVSync2AsyncSubmitTask` | Jimeng video 3.0, 1080P, text-to-video. |
| `video-v30-i2v-first-1080p` | `jimeng_i2v_first_v30_1080` | `CVSync2AsyncSubmitTask` | First-frame image-to-video, 1080P. |
| `video-v30-i2v-first-tail-1080p` | `jimeng_i2v_first_tail_v30_1080` | `CVSync2AsyncSubmitTask` | First and last frame image-to-video, 1080P. |
| `video-v30-720p` | `jimeng_t2v_v30` | `CVSync2AsyncSubmitTask` | Jimeng video 3.0, 720P, text-to-video. |
| `video-v30-i2v-first-720p` | `jimeng_i2v_first_v30` | `CVSync2AsyncSubmitTask` | First-frame image-to-video, 720P. |
| `video-v30-i2v-first-tail-720p` | `jimeng_i2v_first_tail_v30` | `CVSync2AsyncSubmitTask` | First and last frame image-to-video, 720P. |

Image:

| Alias | req_key | Default action | Notes |
| --- | --- | --- | --- |
| `image-v46` | `jimeng_t2i_v46` | `CVSync2AsyncSubmitTask` | Jimeng image generation 4.6. If the account uses a different gray-release key, pass `--req-key`. |
| `image-v40` | `jimeng_t2i_v40` | `CVSync2AsyncSubmitTask` | Jimeng image generation 4.0. |
| `image-v30` | `high_aes_general_v30l_zt2i` | `CVProcess` | Image generation 3.0 series, synchronous endpoint. |
| `jimeng-t2i-v30` | `jimeng_t2i_v30` | `CVSync2AsyncSubmitTask` | Jimeng same-origin text-to-image 3.0. |
| `jimeng-t2i-v31` | `jimeng_t2i_v31` | `CVSync2AsyncSubmitTask` | Jimeng same-origin text-to-image 3.1. |
| `image-legacy` | `jimeng_high_aes_general_v21_L` | `CVProcess` | Legacy Jimeng image generation key seen in older integrations. |

## Common Request Fields

Images:

- `prompt`: required text prompt.
- `width` and `height`: exact pixel size. The script can derive these from `--size` or `--ratio`.
- `return_url`: default `true`.
- `seed`: default `-1`.
- `scale`: optional text influence / guidance; defaults depend on the selected model.
- `image_urls`: one or more input image URLs for image-to-image when supported.
- `binary_data_base64`: local images encoded by the script from `--image-file`.
- `logo_info`: watermark settings. The script defaults to no logo.

Videos:

- `prompt`: required text prompt.
- `frames`: use `121` for 5s or `241` for 10s when the backend expects frame count.
- `aspect_ratio`: `16:9`, `4:3`, `1:1`, `3:4`, `9:16`, or `21:9`.
- `seed`: default `-1`.
- `image_urls` or `binary_data_base64`: one image for first-frame generation; two images for first-tail generation where supported.

## Troubleshooting

- `Invalid Authorization`: verify AK/SK, region, service, local clock, and that the request is signed instead of using Bearer auth.
- `Text Risk Not Pass` or similar risk codes: revise the prompt or input images.
- `Request Has Reached API Limit`: wait and retry with a lower rate.
- `req_key` errors: confirm the account has the selected Jimeng capability enabled, or pass the exact console-provided `--req-key`.
- Empty result while task is running: keep polling with `result --task-id`.

## Source Notes

The official Volcengine Jimeng documentation pages list these products and update dates:

- Video generation 3.0 Pro API doc, updated 2025-12-01.
- Video generation 3.0 1080P API doc, updated 2025-09-01.
- Image generation 4.6 API doc, updated 2026-03-31.

Volcengine documentation pages require JavaScript for full tables, so this skill keeps model mappings editable through `--req-key`.
