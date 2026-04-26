#!/usr/bin/env python3
"""Call Volcengine Jimeng image/video APIs with IAM v4 signing."""

from __future__ import annotations

import argparse
import base64
import hashlib
import hmac
import json
import mimetypes
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


ENDPOINT = os.environ.get("JIMENG_API_URL", "https://visual.volcengineapi.com")
VERSION = os.environ.get("JIMENG_API_VERSION", "2022-08-31")
REGION = os.environ.get("JIMENG_REGION", "cn-north-1")
SERVICE = os.environ.get("JIMENG_SERVICE", "cv")
TIMEOUT = int(os.environ.get("JIMENG_API_TIMEOUT", "120"))
POLL_INTERVAL = float(os.environ.get("JIMENG_POLL_INTERVAL", "3"))
MAX_POLL_ATTEMPTS = int(os.environ.get("JIMENG_MAX_POLL_ATTEMPTS", "120"))


MODELS = {
    "video-v30-pro-1080p": ("jimeng_ti2v_v30_pro", "CVSync2AsyncSubmitTask"),
    "video-v30-1080p": ("jimeng_t2v_v30_1080p", "CVSync2AsyncSubmitTask"),
    "video-v30-i2v-first-1080p": ("jimeng_i2v_first_v30_1080", "CVSync2AsyncSubmitTask"),
    "video-v30-i2v-first-tail-1080p": ("jimeng_i2v_first_tail_v30_1080", "CVSync2AsyncSubmitTask"),
    "video-v30-720p": ("jimeng_t2v_v30", "CVSync2AsyncSubmitTask"),
    "video-v30-i2v-first-720p": ("jimeng_i2v_first_v30", "CVSync2AsyncSubmitTask"),
    "video-v30-i2v-first-tail-720p": ("jimeng_i2v_first_tail_v30", "CVSync2AsyncSubmitTask"),
    "image-v46": ("jimeng_t2i_v46", "CVSync2AsyncSubmitTask"),
    "image-v40": ("jimeng_t2i_v40", "CVSync2AsyncSubmitTask"),
    "image-v30": ("high_aes_general_v30l_zt2i", "CVProcess"),
    "jimeng-t2i-v30": ("jimeng_t2i_v30", "CVSync2AsyncSubmitTask"),
    "jimeng-t2i-v31": ("jimeng_t2i_v31", "CVSync2AsyncSubmitTask"),
    "image-legacy": ("jimeng_high_aes_general_v21_L", "CVProcess"),
}

SIZE_PRESETS = {
    "1K": (1024, 1024),
    "2K": (2048, 2048),
    "4K": (4096, 4096),
}

RATIO_SIZES = {
    "1:1": (2048, 2048),
    "4:3": (2304, 1728),
    "3:4": (1728, 2304),
    "16:9": (2560, 1440),
    "9:16": (1440, 2560),
    "3:2": (2496, 1664),
    "2:3": (1664, 2496),
}


def sha256_hex(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def hmac_sha256(key: bytes, msg: str) -> bytes:
    return hmac.new(key, msg.encode("utf-8"), hashlib.sha256).digest()


def get_credentials() -> tuple[str, str]:
    ak = os.environ.get("HS_ENGINE_KEY")
    sk = os.environ.get("HS_ENGINE_SECRET")
    if not ak or not sk:
        raise SystemExit("Missing HS_ENGINE_KEY or HS_ENGINE_SECRET in environment.")
    return ak, sk


def canonical_query(params: dict[str, str]) -> str:
    return urllib.parse.urlencode(sorted(params.items()), quote_via=urllib.parse.quote)


def sign_headers(action: str, body: bytes) -> tuple[str, dict[str, str]]:
    access_key, secret_key = get_credentials()
    parsed = urllib.parse.urlparse(ENDPOINT)
    host = parsed.netloc
    now = datetime.now(timezone.utc)
    x_date = now.strftime("%Y%m%dT%H%M%SZ")
    short_date = now.strftime("%Y%m%d")
    payload_hash = sha256_hex(body)
    query = canonical_query({"Action": action, "Version": VERSION})

    headers_to_sign = {
        "content-type": "application/json",
        "host": host,
        "x-content-sha256": payload_hash,
        "x-date": x_date,
    }
    signed_headers = ";".join(headers_to_sign)
    canonical_headers = "".join(f"{key}:{headers_to_sign[key]}\n" for key in headers_to_sign)
    canonical_request = "\n".join(
        ["POST", "/", query, canonical_headers, signed_headers, payload_hash]
    )
    credential_scope = f"{short_date}/{REGION}/{SERVICE}/request"
    string_to_sign = "\n".join(
        ["HMAC-SHA256", x_date, credential_scope, sha256_hex(canonical_request.encode("utf-8"))]
    )

    k_date = hmac_sha256(secret_key.encode("utf-8"), short_date)
    k_region = hmac_sha256(k_date, REGION)
    k_service = hmac_sha256(k_region, SERVICE)
    k_signing = hmac_sha256(k_service, "request")
    signature = hmac.new(k_signing, string_to_sign.encode("utf-8"), hashlib.sha256).hexdigest()
    authorization = (
        f"HMAC-SHA256 Credential={access_key}/{credential_scope}, "
        f"SignedHeaders={signed_headers}, Signature={signature}"
    )
    headers = {
        "Content-Type": "application/json",
        "Host": host,
        "X-Content-Sha256": payload_hash,
        "X-Date": x_date,
        "Authorization": authorization,
    }
    return query, headers


def request(action: str, payload: dict[str, Any]) -> dict[str, Any]:
    body = json.dumps(payload, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    query, headers = sign_headers(action, body)
    url = f"{ENDPOINT.rstrip('/')}/?{query}"
    req = urllib.request.Request(url, data=body, headers=headers, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT) as resp:
            text = resp.read().decode("utf-8")
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")
        raise SystemExit(f"HTTP {exc.code}: {detail}") from exc
    except urllib.error.URLError as exc:
        raise SystemExit(f"Request failed: {exc}") from exc
    try:
        return json.loads(text)
    except json.JSONDecodeError as exc:
        raise SystemExit(f"Non-JSON response: {text[:1000]}") from exc


def encode_image(path: str) -> str:
    file_path = Path(path)
    data = file_path.read_bytes()
    mime, _ = mimetypes.guess_type(file_path.name)
    if mime and mime not in {"image/jpeg", "image/png", "image/webp"}:
        print(f"warning: unexpected image MIME {mime}; sending base64 anyway", file=sys.stderr)
    return base64.b64encode(data).decode("ascii")


def parse_size(size: str | None, ratio: str | None, width: int | None, height: int | None) -> tuple[int, int]:
    if width and height:
        return width, height
    if width or height:
        raise SystemExit("--width and --height must be provided together.")
    if size:
        normalized = size.upper()
        if normalized in SIZE_PRESETS:
            return SIZE_PRESETS[normalized]
        if "X" in normalized:
            left, right = normalized.split("X", 1)
            return int(left), int(right)
        raise SystemExit(f"Unsupported --size {size}. Use 1K, 2K, 4K, or WxH.")
    if ratio:
        if ratio not in RATIO_SIZES:
            raise SystemExit(f"Unsupported --ratio {ratio} for image size.")
        return RATIO_SIZES[ratio]
    return SIZE_PRESETS["2K"]


def extract_task_id(resp: dict[str, Any]) -> str | None:
    candidates = [
        resp.get("task_id"),
        resp.get("TaskId"),
        resp.get("taskId"),
        resp.get("id"),
    ]
    data = resp.get("data")
    if isinstance(data, dict):
        candidates.extend([data.get("task_id"), data.get("TaskId"), data.get("taskId"), data.get("id")])
    result = resp.get("Result")
    if isinstance(result, dict):
        candidates.extend([result.get("task_id"), result.get("TaskId"), result.get("taskId"), result.get("id")])
    return next((str(item) for item in candidates if item), None)


def extract_urls(obj: Any) -> list[str]:
    urls: list[str] = []
    if isinstance(obj, dict):
        for key, value in obj.items():
            if isinstance(value, str) and value.startswith(("http://", "https://")):
                urls.append(value)
            elif key in {"image_urls", "video_urls", "url", "urls", "result_urls"}:
                urls.extend(extract_urls(value))
            elif isinstance(value, (dict, list)):
                urls.extend(extract_urls(value))
    elif isinstance(obj, list):
        for item in obj:
            urls.extend(extract_urls(item))
    elif isinstance(obj, str) and obj.startswith(("http://", "https://")):
        urls.append(obj)
    return list(dict.fromkeys(urls))


def extract_base64_assets(obj: Any) -> list[str]:
    assets: list[str] = []
    if isinstance(obj, dict):
        value = obj.get("binary_data_base64")
        if isinstance(value, list):
            assets.extend(item for item in value if isinstance(item, str) and item)
        for nested in obj.values():
            if isinstance(nested, (dict, list)):
                assets.extend(extract_base64_assets(nested))
    elif isinstance(obj, list):
        for item in obj:
            assets.extend(extract_base64_assets(item))
    return assets


def sanitize_response(obj: Any) -> Any:
    if isinstance(obj, dict):
        sanitized: dict[str, Any] = {}
        for key, value in obj.items():
            if key == "binary_data_base64" and isinstance(value, list):
                sanitized[key] = [
                    f"<base64 length={len(item)} chars>" if isinstance(item, str) else item
                    for item in value
                ]
            else:
                sanitized[key] = sanitize_response(value)
        return sanitized
    if isinstance(obj, list):
        return [sanitize_response(item) for item in obj]
    return obj


def print_json(resp: dict[str, Any]) -> None:
    print(json.dumps(sanitize_response(resp), ensure_ascii=False, indent=2))


def is_final(resp: dict[str, Any]) -> bool:
    if extract_urls(resp) or extract_base64_assets(resp):
        return True
    data = resp.get("data")
    status = data.get("status") if isinstance(data, dict) else resp.get("task_status")
    if not isinstance(status, str):
        return False
    return status.lower() in {"done", "success", "succeeded", "completed"}


def save_first_asset(resp: dict[str, Any], output: str) -> None:
    urls = extract_urls(resp)
    if urls:
        with urllib.request.urlopen(urls[0], timeout=TIMEOUT) as src:
            Path(output).write_bytes(src.read())
        print(f"Downloaded {urls[0]} -> {output}", file=sys.stderr)
        return
    assets = extract_base64_assets(resp)
    if assets:
        Path(output).write_bytes(base64.b64decode(assets[0]))
        print(f"Decoded base64 asset -> {output}", file=sys.stderr)
        return
    else:
        print("No downloadable URL or base64 asset found in response.", file=sys.stderr)
        return


def poll(task_id: str, req_key: str | None, output: str | None, raw: bool, once: bool = False) -> dict[str, Any]:
    payload: dict[str, Any] = {"task_id": task_id}
    if req_key:
        payload["req_key"] = req_key
    last: dict[str, Any] = {}
    max_attempts = 1 if once else MAX_POLL_ATTEMPTS
    for attempt in range(1, max_attempts + 1):
        last = request("CVSync2AsyncGetResult", payload)
        if raw:
            print_json(last)
        if is_final(last):
            if output:
                save_first_asset(last, output)
            return last
        if once:
            return last
        print(f"poll {attempt}/{MAX_POLL_ATTEMPTS}: task not ready", file=sys.stderr)
        time.sleep(POLL_INTERVAL)
    raise SystemExit(json.dumps({"error": "poll_timeout", "last_response": last}, ensure_ascii=False, indent=2))


def base_payload(args: argparse.Namespace) -> dict[str, Any]:
    req_key, default_action = MODELS.get(args.model or "", ("", "CVProcess"))
    if args.req_key:
        req_key = args.req_key
    if not req_key:
        raise SystemExit("Unknown model. Use --model from the alias list or pass --req-key.")
    args.action = args.action or default_action
    payload: dict[str, Any] = {"req_key": req_key, "prompt": args.prompt, "seed": args.seed}
    if args.image_url:
        payload["image_urls"] = args.image_url
    if args.image_file:
        payload["binary_data_base64"] = [encode_image(path) for path in args.image_file]
    if args.extra:
        for item in args.extra:
            key, value = item.split("=", 1)
            try:
                payload[key] = json.loads(value)
            except json.JSONDecodeError:
                payload[key] = value
    return payload


def cmd_image(args: argparse.Namespace) -> None:
    payload = base_payload(args)
    width, height = parse_size(args.size, args.ratio, args.width, args.height)
    payload.update(
        {
            "width": width,
            "height": height,
            "return_url": not args.no_return_url,
            "logo_info": {
                "add_logo": args.watermark,
                "position": 0,
                "language": 0,
                "opacity": 0.3,
            },
        }
    )
    if args.scale is not None:
        payload["scale"] = args.scale
    run_generation(args, payload)


def cmd_video(args: argparse.Namespace) -> None:
    payload = base_payload(args)
    payload["aspect_ratio"] = args.ratio
    payload["frames"] = 24 * args.duration + 1
    payload["duration"] = args.duration
    run_generation(args, payload)


def run_generation(args: argparse.Namespace, payload: dict[str, Any]) -> None:
    if args.dry_run:
        print(json.dumps({"action": args.action, "payload": payload}, ensure_ascii=False, indent=2))
        return
    resp = request(args.action, payload)
    print_json(resp)
    if args.action == "CVSync2AsyncSubmitTask" and args.wait:
        task_id = extract_task_id(resp)
        if not task_id:
            raise SystemExit("Async response did not include a task id.")
        poll(task_id, payload.get("req_key"), args.output, args.json)
    elif args.output:
        save_first_asset(resp, args.output)


def cmd_result(args: argparse.Namespace) -> None:
    resp = poll(args.task_id, args.req_key, args.output, args.json, args.once)
    if not args.json:
        print_json(resp)


def add_common(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--model", choices=sorted(MODELS), help="Friendly model alias.")
    parser.add_argument("--req-key", help="Exact Volcengine req_key; overrides --model.")
    parser.add_argument("--action", choices=["CVProcess", "CVSync2AsyncSubmitTask"], help="Override submit Action.")
    parser.add_argument("--prompt", required=True)
    parser.add_argument("--seed", type=int, default=-1)
    parser.add_argument("--image-url", action="append", help="Input image URL. Repeat for multiple images.")
    parser.add_argument("--image-file", action="append", help="Local input image to base64 encode. Repeat for multiple images.")
    parser.add_argument("--extra", action="append", default=[], help="Additional body field as key=json_value or key=value.")
    parser.add_argument("--wait", action="store_true", help="Poll async task until final result.")
    parser.add_argument("--output", help="Download the first returned URL to this path.")
    parser.add_argument("--dry-run", action="store_true", help="Print request payload without calling the API.")
    parser.add_argument("--json", action="store_true", help="Print every poll response as JSON.")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Call Volcengine Jimeng image/video generation APIs.")
    sub = parser.add_subparsers(dest="command", required=True)

    image = sub.add_parser("image", help="Generate an image.")
    add_common(image)
    image.add_argument("--size", help="1K, 2K, 4K, or WxH. Defaults to 2K when --ratio is omitted.")
    image.add_argument("--ratio", help="Aspect ratio preset used when --size is omitted.")
    image.add_argument("--width", type=int)
    image.add_argument("--height", type=int)
    image.add_argument("--scale", type=float)
    image.add_argument("--watermark", action="store_true")
    image.add_argument("--no-return-url", action="store_true")
    image.set_defaults(func=cmd_image)

    video = sub.add_parser("video", help="Generate a video.")
    add_common(video)
    video.add_argument("--ratio", default="16:9", choices=["16:9", "4:3", "1:1", "3:4", "9:16", "21:9"])
    video.add_argument("--duration", type=int, default=5, choices=[5, 10])
    video.set_defaults(func=cmd_video)

    result = sub.add_parser("result", help="Poll an async task result.")
    result.add_argument("--task-id", required=True)
    result.add_argument("--req-key")
    result.add_argument("--output")
    result.add_argument("--json", action="store_true")
    result.add_argument("--once", action="store_true", help="Query once without polling.")
    result.set_defaults(func=cmd_result)

    return parser


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
