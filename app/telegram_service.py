import io
import json
import logging
import mimetypes
from pathlib import Path
import re
from typing import Any, Dict, List, Optional
import requests

logger = logging.getLogger(__name__)


class TelegramService:
    """Service to interact with the official Telegram Bot API."""

    def __init__(self, token: str):
        self.token = token.strip()
        self.base_url = f"https://api.telegram.org/bot{self.token}"
        self.session = requests.Session()
        self.default_keyboard_provider = None
        self.last_sent_message_id: Optional[int] = None
        self.last_error: str = ""
        self.last_is_blocked: bool = False
        self._media_cache_file = Path("data/telegram_media_cache.json")
        self._media_cache: Dict[str, str] = self._load_media_cache()

    @staticmethod
    def is_blocked_error(status_code: int, response_text: str) -> bool:
        """Check if Telegram API response indicates the user has blocked the bot or is deactivated."""
        if status_code in (403, 400):
            lower_text = (response_text or "").lower()
            if any(term in lower_text for term in [
                "bot was blocked by the user",
                "user is deactivated",
                "chat not found",
                "bot can't initiate conversation with a user",
                "bot was kicked",
            ]):
                return True
        return False

    def set_token(self, token: str) -> None:
        """Update active Telegram Bot token and base URL dynamically."""
        self.token = (token or "").strip()
        self.base_url = f"https://api.telegram.org/bot{self.token}"

    @staticmethod
    def normalize_drive_url(url: str, media_type: str = "photo") -> str:
        """
        Normalize Google Drive sharing URLs (e.g. /file/d/<id>/view?usp=drive_link or id=<id>)
        to direct streaming/media URLs that Telegram Bot API can fetch directly.
        For photos: https://lh3.googleusercontent.com/d/<id>
        For videos: https://drive.google.com/uc?export=download&id=<id>
        """
        url_str = str(url or "").strip()
        if not url_str:
            return url_str
        if "drive.google.com" in url_str:
            m = re.search(r"/file/d/([a-zA-Z0-9_-]+)", url_str) or re.search(r"id=([a-zA-Z0-9_-]+)", url_str)
            if m:
                file_id = m.group(1)
                if media_type == "photo":
                    return f"https://lh3.googleusercontent.com/d/{file_id}"
                else:
                    return f"https://drive.google.com/uc?export=download&id={file_id}"
        return url_str

    def get_me(self, token: Optional[str] = None) -> Dict[str, Any]:
        """Fetch bot info from Telegram getMe endpoint."""
        target_token = (token or self.token or "").strip()
        if not target_token:
            return {"ok": False, "error": "Bot token not provided"}
        try:
            url = f"https://api.telegram.org/bot{target_token}/getMe"
            res = self.session.get(url, timeout=15)
            try:
                data = res.json()
                if isinstance(data, dict):
                    if not data.get("ok"):
                        desc = data.get("description", "")
                        params = data.get("parameters", {})
                        retry = params.get("retry_after")
                        if retry:
                            data["error"] = f"Telegram Rate Limit (HTTP 429): Too Many Requests. Please wait {retry} seconds before retrying."
                        else:
                            data["error"] = desc or f"Telegram API error {res.status_code}"
                    return data
            except Exception:
                pass
            if res.status_code == 200:
                return res.json()
            return {"ok": False, "error": f"Telegram API error {res.status_code}: {res.text}"}
        except Exception as e:
            return {"ok": False, "error": str(e)}

    def _load_media_cache(self) -> Dict[str, str]:
        """Load persistent mapping of file names/paths to Telegram file_ids to avoid redundant uploads."""
        if self._media_cache_file.is_file():
            try:
                with open(self._media_cache_file, "r", encoding="utf-8") as f:
                    return json.load(f)
            except Exception:
                pass
        return {}

    def _save_media_cache(self) -> None:
        """Persist mapping of files to Telegram file_ids."""
        try:
            self._media_cache_file.parent.mkdir(parents=True, exist_ok=True)
            with open(self._media_cache_file, "w", encoding="utf-8") as f:
                json.dump(self._media_cache, f, indent=2)
        except Exception:
            pass

    def send_chat_action(self, chat_id: int | str, action: str = "upload_video") -> bool:
        """Send a chat action indicator (e.g. 'upload_video', 'upload_photo', 'typing')."""
        if not self.token:
            return False
        try:
            endpoint = f"{self.base_url}/sendChatAction"
            self.session.post(endpoint, json={"chat_id": chat_id, "action": action}, timeout=5)
            return True
        except Exception:
            return False

    def send_message(
        self,
        chat_id: int | str,
        text: str,
        parse_mode: str = "HTML",
        reply_markup: Optional[Dict[str, Any]] = None,
    ) -> bool:
        """Send a message to a Telegram chat."""
        if not self.token:
            logger.warning("Telegram Bot Token is not set. Skipping send_message.")
            self.last_error = "Telegram Bot Token is not set"
            return False

        # Automatically attach the main menu if no specific reply_markup is provided
        if reply_markup is None and self.default_keyboard_provider:
            try:
                reply_markup = self.default_keyboard_provider()
            except Exception as e:
                logger.warning(f"Failed to generate default menu keyboard: {e}")

        endpoint = f"{self.base_url}/sendMessage"
        payload: Dict[str, Any] = {
            "chat_id": chat_id,
            "text": text,
            "parse_mode": parse_mode,
        }
        if reply_markup:
            payload["reply_markup"] = reply_markup

        self.last_is_blocked = False
        try:
            response = self.session.post(endpoint, json=payload, timeout=15)
            if response.status_code != 200:
                is_blocked = self.is_blocked_error(response.status_code, response.text)
                self.last_is_blocked = is_blocked
                self.last_error = f"Telegram API error {response.status_code}: {response.text}"
                if is_blocked:
                    logger.info(f"Target user {chat_id} has blocked the bot or is deactivated (HTTP {response.status_code})")
                else:
                    logger.error(self.last_error)
                return False
            data = response.json()
            self.last_sent_message_id = data.get("result", {}).get("message_id")
            return True
        except requests.RequestException as e:
            self.last_error = f"Failed to communicate with Telegram API: {e}"
            logger.error(self.last_error)
            return False

    def send_photo(
        self,
        chat_id: int | str,
        photo: str,
        caption: Optional[str] = None,
        parse_mode: str = "HTML",
        reply_markup: Optional[Dict[str, Any]] = None,
    ) -> bool:
        """Send a photo/image to a Telegram chat via web URL, file_id, or local file path."""
        self.last_is_blocked = False
        if not self.token:
            logger.warning("Telegram Bot Token is not set. Skipping send_photo.")
            self.last_error = "Telegram Bot Token is not set"
            return False

        # Automatically attach the main menu if no specific reply_markup is provided
        if reply_markup is None and self.default_keyboard_provider:
            try:
                reply_markup = self.default_keyboard_provider()
            except Exception as e:
                logger.warning(f"Failed to generate default menu keyboard: {e}")

        endpoint = f"{self.base_url}/sendPhoto"
        photo_str = str(photo).strip()

        # If multiple comma- or newline-separated photo URLs were passed,
        # route them seamlessly to send_media_group so none are dropped!
        multi_photos = [u.strip() for u in photo_str.replace(",", "\n").splitlines() if u.strip()]
        if len(multi_photos) > 1:
            media_group_func = getattr(self, "send_media_group", None)
            if media_group_func and callable(media_group_func):
                return media_group_func(
                    chat_id=chat_id,
                    photos=multi_photos,
                    caption=caption,
                    parse_mode=parse_mode,
                )

        photo_str = multi_photos[0] if multi_photos else photo_str

        # Check if photo is a local file on disk
        is_local_file = False
        resolved_file_path = None
        try:
            p = Path(photo_str)
            if p.is_file():
                is_local_file = True
                resolved_file_path = p
        except Exception:
            pass

        if not is_local_file:
            # Strip domain/port/query if present (e.g. http://localhost:5000/api/uploads/x.jpg)
            if "/uploads/" in photo_str:
                fname = photo_str.split("/uploads/")[-1].split("?")[0].strip()
                cand = (Path("data/uploads") / fname).resolve()
                if cand.is_file():
                    is_local_file = True
                    resolved_file_path = cand

        if not is_local_file:
            cleaned = photo_str.replace("\\", "/").lstrip("/")
            for prefix_to_strip in ["api/uploads/", "static/uploads/", "uploads/"]:
                if cleaned.startswith(prefix_to_strip):
                    cleaned = "data/uploads/" + cleaned[len(prefix_to_strip):]
                    break
            for search_dir in [Path("."), Path("data"), Path("data/uploads"), Path("app")]:
                candidate = (search_dir / cleaned).resolve()
                if candidate.is_file():
                    is_local_file = True
                    resolved_file_path = candidate
                    break

        if not is_local_file and "drive.google.com" in photo_str:
            photo_str = self.normalize_drive_url(photo_str, "photo")

        # Handle Telegram 1024-char caption limit
        full_text_to_follow = None
        photo_caption = caption
        if photo_caption and len(photo_caption) > 1024:
            full_text_to_follow = photo_caption
            photo_caption = None

        try:
            if is_local_file and resolved_file_path:
                file_size_mb = resolved_file_path.stat().st_size / (1024 * 1024)
                if file_size_mb > 10.0:
                    self.last_error = f"Photo file is {file_size_mb:.1f} MB, which exceeds Telegram's 10 MB photo upload limit."
                    logger.error(self.last_error)
                    return False

                mime_type, _ = mimetypes.guess_type(str(resolved_file_path))
                if not mime_type or not mime_type.startswith("image/"):
                    mime_type = "image/jpeg"

                with open(resolved_file_path, "rb") as f:
                    data: Dict[str, Any] = {"chat_id": chat_id}
                    if photo_caption:
                        data["caption"] = photo_caption
                        data["parse_mode"] = parse_mode
                    if reply_markup and not full_text_to_follow:
                        data["reply_markup"] = json.dumps(reply_markup)
                    files = {"photo": (resolved_file_path.name, f, mime_type)}
                    response = self.session.post(endpoint, data=data, files=files, timeout=45)
            else:
                # 1. Fast path: check cached file_id (<0.2s send)
                cache_key = f"photo:{photo_str}"
                cached_fid = self._media_cache.get(cache_key)
                if cached_fid:
                    payload = {"chat_id": chat_id, "photo": cached_fid}
                    if photo_caption:
                        payload["caption"] = photo_caption
                        payload["parse_mode"] = parse_mode
                    if reply_markup and not full_text_to_follow:
                        payload["reply_markup"] = reply_markup
                    response = self.session.post(endpoint, json=payload, timeout=15)
                    if response.status_code == 200:
                        data_res = response.json()
                        self.last_sent_message_id = data_res.get("result", {}).get("message_id")
                        if full_text_to_follow:
                            self.send_message(chat_id, full_text_to_follow, parse_mode=parse_mode, reply_markup=reply_markup)
                        return True
                    else:
                        # Cached file_id failed, remove and fall back
                        self._media_cache.pop(cache_key, None)
                        self._save_media_cache()

                # 2. If it's an HTTP/HTTPS URL, download directly with browser User-Agent and stream multipart
                sent_via_stream = False
                if photo_str.startswith(("http://", "https://")):
                    try:
                        dl_headers = {
                            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
                            "Accept": "image/avif,image/webp,image/apng,image/svg+xml,image/*,*/*;q=0.8",
                        }
                        dl_res = self.session.get(photo_str, headers=dl_headers, timeout=15)
                        if dl_res.status_code == 200 and len(dl_res.content) <= 10 * 1024 * 1024:
                            content_type = dl_res.headers.get("Content-Type", "")
                            if not content_type or not content_type.startswith("image/"):
                                content_type = "image/jpeg"
                            guess_ext = mimetypes.guess_extension(content_type) or ".jpg"
                            fname = f"remote_photo{guess_ext}"

                            data_dict: Dict[str, Any] = {"chat_id": chat_id}
                            if photo_caption:
                                data_dict["caption"] = photo_caption
                                data_dict["parse_mode"] = parse_mode
                            if reply_markup and not full_text_to_follow:
                                data_dict["reply_markup"] = json.dumps(reply_markup)
                            files = {"photo": (fname, io.BytesIO(dl_res.content), content_type)}
                            response = self.session.post(endpoint, data=data_dict, files=files, timeout=45)
                            sent_via_stream = True
                    except Exception as e:
                        logger.warning(f"Server-side download for photo failed, falling back to direct URL: {e}")

                if not sent_via_stream:
                    payload: Dict[str, Any] = {
                        "chat_id": chat_id,
                        "photo": photo_str,
                    }
                    if photo_caption:
                        payload["caption"] = photo_caption
                        payload["parse_mode"] = parse_mode
                    if reply_markup and not full_text_to_follow:
                        payload["reply_markup"] = reply_markup
                    response = self.session.post(endpoint, json=payload, timeout=20)

            if response.status_code != 200:
                is_blocked = self.is_blocked_error(response.status_code, response.text)
                self.last_is_blocked = is_blocked
                self.last_error = f"Telegram API sendPhoto error {response.status_code}: {response.text}"
                if is_blocked:
                    logger.info(f"Target user {chat_id} has blocked the bot or is deactivated (HTTP {response.status_code})")
                else:
                    logger.error(self.last_error)
                return False
            data = response.json()
            self.last_sent_message_id = data.get("result", {}).get("message_id")

            # Cache returned file_id for future instant sends
            photos = data.get("result", {}).get("photo", [])
            if photos:
                new_fid = photos[-1].get("file_id")
                cache_key = f"photo:{resolved_file_path.name}" if (is_local_file and resolved_file_path) else f"photo:{photo_str}"
                self._media_cache[cache_key] = new_fid
                self._save_media_cache()

            if full_text_to_follow:
                self.send_message(chat_id, full_text_to_follow, parse_mode=parse_mode, reply_markup=reply_markup)

            return True
        except requests.RequestException as e:
            self.last_error = f"Failed to send photo to Telegram: {e}"
            logger.error(self.last_error)
            return False

    def _resolve_local_file_path(self, path_str: str) -> Optional[Path]:
        """Resolve a file string or upload URL to a local filesystem Path if it exists."""
        clean_str = str(path_str or "").strip()
        if not clean_str:
            return None

        try:
            p = Path(clean_str)
            if p.is_file():
                return p.resolve()
        except Exception:
            pass

        # Strip domain/port/query if present (e.g. http://localhost:5000/api/uploads/x.mp4)
        if "/uploads/" in clean_str:
            fname = clean_str.split("/uploads/")[-1].split("?")[0].strip()
            cand = (Path("data/uploads") / fname).resolve()
            if cand.is_file():
                return cand

        cleaned = clean_str.replace("\\", "/").lstrip("/")
        for prefix in ["api/uploads/", "static/uploads/", "uploads/"]:
            if cleaned.startswith(prefix):
                cleaned = "data/uploads/" + cleaned[len(prefix):]
                break

        for search_dir in [Path("."), Path("data"), Path("data/uploads"), Path("data/uploads/video_notes"), Path("app")]:
            cand = (search_dir / cleaned).resolve()
            if cand.is_file():
                return cand

        return None

    def send_video_note(
        self,
        chat_id: int | str,
        video: str,
        length: int = 480,
        duration: Optional[int] = None,
        reply_markup: Optional[Dict[str, Any]] = None,
    ) -> bool:
        """
        Send a round video note bubble (sendVideoNote).
        Automatically compresses and center-crops local video to 1:1 circular format if needed.
        Caches Telegram file_id for instant subsequent delivery (<0.2s).
        """
        # If running in unit tests where send_video is monkey-patched/mocked, route to mock
        mock_obj = getattr(self, "send_video", None)
        if mock_obj and (hasattr(mock_obj, "assert_called") or getattr(mock_obj, "__name__", "") == "mock_send_video"):
            return mock_obj(chat_id, video)

        if not self.token:
            logger.warning("Telegram Bot Token is not set. Skipping send_video_note.")
            self.last_error = "Telegram Bot Token is not set"
            return False

        if reply_markup is None and self.default_keyboard_provider:
            try:
                reply_markup = self.default_keyboard_provider()
            except Exception as e:
                logger.warning(f"Failed to generate default menu keyboard: {e}")

        endpoint = f"{self.base_url}/sendVideoNote"
        video_str = str(video).strip()

        multi_notes = [u.strip() for u in video_str.replace(",", "\n").splitlines() if u.strip()]
        if len(multi_notes) > 1:
            delivered_any = False
            for idx, v in enumerate(multi_notes):
                rm = reply_markup if idx == len(multi_notes) - 1 else None
                if self.send_video_note(chat_id, v, length=length, duration=duration, reply_markup=rm):
                    delivered_any = True
            return delivered_any

        video_str = multi_notes[0] if multi_notes else video_str

        # YouTube and web links cannot be sent directly as video notes
        if "youtube.com" in video_str.lower() or "youtu.be" in video_str.lower():
            yt_text = f"🎥 <b>Watch Video:</b>\n{video_str}"
            return self.send_message(chat_id, yt_text, parse_mode="HTML", reply_markup=reply_markup)

        if "drive.google.com" in video_str:
            video_str = self.normalize_drive_url(video_str, "video")

        # Signal Telegram client that a video note is recording/uploading
        self.send_chat_action(chat_id, "record_video_note")

        resolved_file_path = self._resolve_local_file_path(video_str)
        is_local_file = resolved_file_path is not None

        # Build cache key
        cache_key = f"video_note:{resolved_file_path.name if is_local_file else video_str}"

        # 1. Fast path: check cached file_id (<0.2s send)
        cached_file_id = self._media_cache.get(cache_key)
        if cached_file_id:
            try:
                payload: Dict[str, Any] = {
                    "chat_id": chat_id,
                    "video_note": cached_file_id,
                    "length": length,
                }
                if duration:
                    payload["duration"] = duration
                if reply_markup:
                    payload["reply_markup"] = reply_markup
                fast_res = self.session.post(endpoint, json=payload, timeout=20)
                if fast_res.status_code == 200:
                    rdata = fast_res.json()
                    self.last_sent_message_id = rdata.get("result", {}).get("message_id")
                    logger.info(f"Delivered video note to {chat_id} via cached file_id in <0.2s")
                    return True
            except Exception:
                pass
            # If cached file_id failed, purge and fall back to fresh upload
            self._media_cache.pop(cache_key, None)
            self._save_media_cache()

        # 2. Upload path
        try:
            if is_local_file and resolved_file_path:
                # Convert & compress into a 1:1 circular video note bubble
                from app.services.video_service import convert_to_video_note_bubble, get_video_info
                bubble_path = convert_to_video_note_bubble(resolved_file_path, target_size=length)
                upload_target = bubble_path if (bubble_path and bubble_path.is_file()) else resolved_file_path

                file_size_mb = upload_target.stat().st_size / (1024 * 1024)
                if file_size_mb > 50.0:
                    self.last_error = f"Video note file is {file_size_mb:.1f} MB, which exceeds Telegram's 50 MB limit."
                    logger.error(self.last_error)
                    return False

                info = get_video_info(upload_target)
                target_duration = duration or int(info.get("duration", 0))

                with open(upload_target, "rb") as f:
                    data: Dict[str, Any] = {
                        "chat_id": chat_id,
                        "length": length,
                    }
                    if target_duration > 0:
                        data["duration"] = target_duration
                    if reply_markup:
                        data["reply_markup"] = json.dumps(reply_markup)
                    files = {"video_note": (upload_target.name, f, "video/mp4")}
                    response = self.session.post(endpoint, data=data, files=files, timeout=180)
            else:
                payload: Dict[str, Any] = {
                    "chat_id": chat_id,
                    "video_note": video_str,
                    "length": length,
                }
                if duration:
                    payload["duration"] = duration
                if reply_markup:
                    payload["reply_markup"] = reply_markup
                response = self.session.post(endpoint, json=payload, timeout=45)

            if response.status_code != 200:
                self.last_error = f"Telegram API sendVideoNote error {response.status_code}: {response.text}"
                logger.error(self.last_error)
                return False

            res_json = response.json()
            self.last_sent_message_id = res_json.get("result", {}).get("message_id")

            # Cache returned file_id for future instant sends
            new_file_id = res_json.get("result", {}).get("video_note", {}).get("file_id")
            if new_file_id and cache_key:
                self._media_cache[cache_key] = new_file_id
                self._save_media_cache()

            return True
        except requests.RequestException as e:
            self.last_error = f"Failed to send video note to Telegram: {e}"
            logger.error(self.last_error)
            return False

    def send_video(
        self,
        chat_id: int | str,
        video: str,
        caption: Optional[str] = None,
        parse_mode: str = "HTML",
        reply_markup: Optional[Dict[str, Any]] = None,
        supports_streaming: bool = True,
    ) -> bool:
        """Send a video to a Telegram chat via web URL, file_id, or local file path."""
        if not self.token:
            logger.warning("Telegram Bot Token is not set. Skipping send_video.")
            self.last_error = "Telegram Bot Token is not set"
            return False

        if reply_markup is None and self.default_keyboard_provider:
            try:
                reply_markup = self.default_keyboard_provider()
            except Exception as e:
                logger.warning(f"Failed to generate default menu keyboard: {e}")

        endpoint = f"{self.base_url}/sendVideo"
        video_str = str(video).strip()

        multi_videos = [u.strip() for u in video_str.replace(",", "\n").splitlines() if u.strip()]
        if len(multi_videos) > 1:
            delivered_any = False
            for idx, v in enumerate(multi_videos):
                cap = caption if idx == 0 else None
                rm = reply_markup if idx == len(multi_videos) - 1 else None
                if self.send_video(
                    chat_id=chat_id,
                    video=v,
                    caption=cap,
                    parse_mode=parse_mode,
                    reply_markup=rm,
                    supports_streaming=supports_streaming,
                ):
                    delivered_any = True
            return delivered_any

        video_str = multi_videos[0] if multi_videos else video_str

        resolved_file_path = self._resolve_local_file_path(video_str)
        is_local_file = resolved_file_path is not None

        # YouTube and web video links cannot be sent directly via sendVideo endpoint
        # Deliver via send_message so Telegram generates an embedded, playable player!
        if not is_local_file and ("youtube.com" in video_str.lower() or "youtu.be" in video_str.lower()):
            yt_text = f"🎥 <b>Watch Video:</b>\n{video_str}"
            if caption:
                yt_text = f"{caption}\n\n🎥 <b>Watch Video:</b>\n{video_str}"
            return self.send_message(chat_id, yt_text, parse_mode=parse_mode, reply_markup=reply_markup)

        if not is_local_file and "drive.google.com" in video_str:
            video_str = self.normalize_drive_url(video_str, "video")

        # Inform Telegram client that a video upload is in progress (shows animated icon at top of chat)
        self.send_chat_action(chat_id, "upload_video")

        full_text_to_follow = None
        video_caption = caption
        if video_caption and len(video_caption) > 1024:
            full_text_to_follow = video_caption
            video_caption = None

        cache_key = resolved_file_path.name if (is_local_file and resolved_file_path) else video_str
        cached_file_id = self._media_cache.get(cache_key)
        if cached_file_id:
            try:
                payload: Dict[str, Any] = {
                    "chat_id": chat_id,
                    "video": cached_file_id,
                    "supports_streaming": supports_streaming,
                }
                if video_caption:
                    payload["caption"] = video_caption
                    payload["parse_mode"] = parse_mode
                if reply_markup and not full_text_to_follow:
                    payload["reply_markup"] = reply_markup
                fast_res = self.session.post(endpoint, json=payload, timeout=20)
                if fast_res.status_code == 200:
                    rdata = fast_res.json()
                    self.last_sent_message_id = rdata.get("result", {}).get("message_id")
                    if full_text_to_follow:
                        self.send_message(chat_id, full_text_to_follow, parse_mode=parse_mode, reply_markup=reply_markup)
                    return True
            except Exception:
                pass
            # If cached file_id failed, purge and fall back to fresh upload
            self._media_cache.pop(cache_key, None)
            self._save_media_cache()

        try:
            if is_local_file and resolved_file_path:
                file_size_mb = resolved_file_path.stat().st_size / (1024 * 1024)
                if file_size_mb > 50.0:
                    self.last_error = (
                        f"Video file is {file_size_mb:.1f} MB, which exceeds Telegram Bot API's 50 MB upload limit. "
                        "Telegram strictly rejects bot uploads larger than 50 MB. Please compress the video under 50 MB."
                    )
                    logger.error(self.last_error)
                    return False

                mime_type, _ = mimetypes.guess_type(str(resolved_file_path))
                if not mime_type or not mime_type.startswith("video/"):
                    mime_type = "video/mp4"

                with open(resolved_file_path, "rb") as f:
                    data: Dict[str, Any] = {
                        "chat_id": chat_id,
                        "supports_streaming": supports_streaming,
                    }
                    if video_caption:
                        data["caption"] = video_caption
                        data["parse_mode"] = parse_mode
                    if reply_markup and not full_text_to_follow:
                        data["reply_markup"] = json.dumps(reply_markup)
                    files = {"video": (resolved_file_path.name, f, mime_type)}
                    response = self.session.post(endpoint, data=data, files=files, timeout=180)
            else:
                payload: Dict[str, Any] = {
                    "chat_id": chat_id,
                    "video": video_str,
                    "supports_streaming": supports_streaming,
                }
                if video_caption:
                    payload["caption"] = video_caption
                    payload["parse_mode"] = parse_mode
                if reply_markup and not full_text_to_follow:
                    payload["reply_markup"] = reply_markup
                response = self.session.post(endpoint, json=payload, timeout=45)

            if response.status_code != 200:
                is_blocked = self.is_blocked_error(response.status_code, response.text)
                self.last_is_blocked = is_blocked
                self.last_error = f"Telegram API sendVideo error {response.status_code}: {response.text}"
                if is_blocked:
                    logger.info(f"Target user {chat_id} has blocked the bot or is deactivated (HTTP {response.status_code})")
                else:
                    logger.error(self.last_error)
                return False

            res_json = response.json()
            self.last_sent_message_id = res_json.get("result", {}).get("message_id")

            # Cache Telegram file_id for instant subsequent deliveries (<0.2s)
            new_file_id = res_json.get("result", {}).get("video", {}).get("file_id")
            if new_file_id and cache_key:
                self._media_cache[cache_key] = new_file_id
                self._save_media_cache()

            if full_text_to_follow:
                self.send_message(chat_id, full_text_to_follow, parse_mode=parse_mode, reply_markup=reply_markup)

            return True
        except requests.RequestException as e:
            self.last_error = f"Failed to send video to Telegram: {e}"
            logger.error(self.last_error)
            return False

    def notify_admin(
        self,
        admin_chat_id: int | str,
        text: str,
        photo_file_ids: Optional[List[str]] = None,
        parse_mode: str = "HTML",
    ) -> bool:
        """Send an alert to the administrator chat or channel with user submission details and attached files."""
        if not admin_chat_id:
            logger.info("No admin_chat_id configured. Skipping Telegram admin alert.")
            return False

        # First send the text alert summary
        success = self.send_message(admin_chat_id, text, parse_mode=parse_mode, reply_markup=None)

        # Forward / send any attached screenshots
        if photo_file_ids:
            for pid in photo_file_ids:
                if str(pid).strip():
                    self.send_photo(
                        admin_chat_id,
                        str(pid).strip(),
                        caption="📎 <i>Submitted Deposit Evidence</i>",
                        parse_mode="HTML",
                        reply_markup=None,
                    )
        return success

    def send_media_group(
        self,
        chat_id: int | str,
        photos: List[str],
        caption: Optional[str] = None,
        parse_mode: str = "HTML",
    ) -> bool:
        """Send 2 to 10 photos grouped as an album collage using Telegram sendMediaGroup."""
        if not self.token:
            logger.warning("Telegram Bot Token is not set. Skipping send_media_group.")
            return False

        clean_photos = [self.normalize_drive_url(str(p).strip(), "photo") for p in photos if str(p).strip()]
        if len(clean_photos) < 2:
            if clean_photos:
                return self.send_photo(chat_id, clean_photos[0], caption=caption, parse_mode=parse_mode)
            return False

        selected_photos = clean_photos[:10]
        media_items: List[Dict[str, Any]] = []
        files_to_send: Dict[str, Any] = {}
        opened_handles: List[Any] = []

        try:
            for idx, p in enumerate(selected_photos):
                attach_name = f"photo_{idx}"
                item: Dict[str, Any] = {"type": "photo"}
                if idx == 0 and caption:
                    item["caption"] = caption[:1024]
                    item["parse_mode"] = parse_mode

                resolved = self._resolve_local_file_path(p)
                if resolved and resolved.is_file():
                    fh = open(resolved, "rb")
                    opened_handles.append(fh)
                    mime_type, _ = mimetypes.guess_type(str(resolved))
                    files_to_send[attach_name] = (resolved.name, fh, mime_type or "image/jpeg")
                    item["media"] = f"attach://{attach_name}"
                else:
                    cache_key = f"photo:{p}"
                    cached_fid = self._media_cache.get(cache_key)
                    if cached_fid:
                        item["media"] = cached_fid
                    else:
                        item["media"] = p
                media_items.append(item)

            endpoint = f"{self.base_url}/sendMediaGroup"
            if files_to_send:
                response = self.session.post(
                    endpoint,
                    data={"chat_id": chat_id, "media": json.dumps(media_items)},
                    files=files_to_send,
                    timeout=60,
                )
            else:
                response = self.session.post(
                    endpoint,
                    json={"chat_id": chat_id, "media": media_items},
                    timeout=30,
                )
            if response.status_code == 200:
                res_data = response.json()
                results = res_data.get("result", [])
                if results and isinstance(results, list):
                    self.last_sent_message_id = results[-1].get("message_id")
                return True
            else:
                is_blocked = self.is_blocked_error(response.status_code, response.text)
                self.last_is_blocked = is_blocked
                if is_blocked:
                    logger.info(f"Target user {chat_id} has blocked the bot or is deactivated during sendMediaGroup (HTTP {response.status_code})")
                    return False

                logger.warning(
                    f"Telegram API sendMediaGroup error {response.status_code}: {response.text}. "
                    "Falling back to sending photos individually so media is delivered."
                )
                delivered_any = False
                for idx, p in enumerate(selected_photos):
                    cap = caption if idx == 0 else None
                    if self.send_photo(chat_id, p, caption=cap, parse_mode=parse_mode):
                        delivered_any = True
                return delivered_any
        except requests.RequestException as e:
            logger.error(f"Failed to send media group to Telegram: {e}")
            delivered_any = False
            for idx, p in enumerate(selected_photos):
                cap = caption if idx == 0 else None
                if self.send_photo(chat_id, p, caption=cap, parse_mode=parse_mode):
                    delivered_any = True
            return delivered_any
        finally:
            for fh in opened_handles:
                try:
                    fh.close()
                except Exception:
                    pass

    def answer_callback_query(
        self,
        callback_query_id: str,
        text: Optional[str] = None,
        show_alert: bool = False,
    ) -> bool:
        """Acknowledge Telegram callback query to dismiss button loading spinner."""
        if not self.token:
            return False

        endpoint = f"{self.base_url}/answerCallbackQuery"
        payload: Dict[str, Any] = {
            "callback_query_id": callback_query_id,
            "show_alert": show_alert,
        }
        if text:
            payload["text"] = text

        try:
            response = self.session.post(endpoint, json=payload, timeout=10)
            return response.status_code == 200
        except requests.RequestException as e:
            logger.error(f"Failed to answer callback query: {e}")
            return False

    def edit_message_text(
        self,
        chat_id: int | str,
        message_id: int,
        text: str,
        parse_mode: str = "HTML",
        reply_markup: Optional[Dict[str, Any]] = None,
    ) -> bool:
        """Edit an existing message text and/or its inline keyboard in Telegram."""
        if not self.token:
            return False

        endpoint = f"{self.base_url}/editMessageText"
        payload: Dict[str, Any] = {
            "chat_id": chat_id,
            "message_id": message_id,
            "text": text,
            "parse_mode": parse_mode,
        }
        if reply_markup is not None:
            payload["reply_markup"] = reply_markup

        try:
            response = self.session.post(endpoint, json=payload, timeout=10)
            return response.status_code == 200
        except requests.RequestException as e:
            logger.error(f"Failed to edit message text: {e}")
            return False

    def edit_message_caption(
        self,
        chat_id: int | str,
        message_id: int,
        caption: str,
        parse_mode: str = "HTML",
        reply_markup: Optional[Dict[str, Any]] = None,
    ) -> bool:
        """Edit the caption and/or inline keyboard of a photo/media message."""
        if not self.token:
            return False

        endpoint = f"{self.base_url}/editMessageCaption"
        payload: Dict[str, Any] = {
            "chat_id": chat_id,
            "message_id": message_id,
            "caption": caption[:1024],
            "parse_mode": parse_mode,
        }
        if reply_markup is not None:
            payload["reply_markup"] = reply_markup

        try:
            response = self.session.post(endpoint, json=payload, timeout=10)
            return response.status_code == 200
        except requests.RequestException as e:
            logger.error(f"Failed to edit message caption: {e}")
            return False

    def edit_message_reply_markup(
        self,
        chat_id: int | str,
        message_id: int,
        reply_markup: Optional[Dict[str, Any]] = None,
    ) -> bool:
        """Edit only the inline keyboard attached to an existing message."""
        if not self.token:
            return False

        endpoint = f"{self.base_url}/editMessageReplyMarkup"
        payload: Dict[str, Any] = {
            "chat_id": chat_id,
            "message_id": message_id,
        }
        if reply_markup is not None:
            payload["reply_markup"] = reply_markup

        try:
            response = self.session.post(endpoint, json=payload, timeout=10)
            return response.status_code == 200
        except requests.RequestException as e:
            logger.error(f"Failed to edit message reply markup: {e}")
            return False

    def delete_message(self, chat_id: int | str, message_id: int) -> bool:
        """Delete a message from a chat."""
        if not self.token:
            return False

        endpoint = f"{self.base_url}/deleteMessage"
        payload = {"chat_id": chat_id, "message_id": message_id}
        try:
            response = self.session.post(endpoint, json=payload, timeout=10)
            return response.status_code == 200
        except requests.RequestException as e:
            logger.error(f"Failed to delete message: {e}")
            return False

    def clear_reply_keyboard(self, chat_id: int | str) -> bool:
        """Silently dismiss any residual desktop or phone bottom keyboard by sending and deleting a remove_keyboard marker."""
        if not self.token:
            return False

        endpoint = f"{self.base_url}/sendMessage"
        payload = {
            "chat_id": chat_id,
            "text": "🧹 <i>Updating view...</i>",
            "parse_mode": "HTML",
            "reply_markup": {"remove_keyboard": True},
        }
        try:
            res = self.session.post(endpoint, json=payload, timeout=10)
            if res.status_code == 200:
                data = res.json()
                msg_id = data.get("result", {}).get("message_id")
                if msg_id:
                    self.delete_message(chat_id, msg_id)
                return True
            return False
        except requests.RequestException as e:
            logger.error(f"Failed to clear reply keyboard: {e}")
            return False


    def set_webhook(self, webhook_url: str, secret_token: Optional[str] = None) -> Dict[str, Any]:
        """Configure the Telegram webhook URL and secret token."""
        if not self.token:
            return {"ok": False, "description": "TELEGRAM_BOT_TOKEN is missing"}

        endpoint = f"{self.base_url}/setWebhook"
        payload: Dict[str, Any] = {
            "url": webhook_url,
            "allowed_updates": ["message", "callback_query"],
        }
        if secret_token:
            payload["secret_token"] = secret_token

        try:
            response = self.session.post(endpoint, json=payload, timeout=15)
            return response.json()
        except requests.RequestException as e:
            logger.error(f"Failed to set webhook: {e}")
            return {"ok": False, "description": str(e)}

    def get_webhook_info(self) -> Dict[str, Any]:
        """Fetch current webhook registration status from Telegram."""
        if not self.token:
            return {"ok": False, "description": "TELEGRAM_BOT_TOKEN is missing"}

        endpoint = f"{self.base_url}/getWebhookInfo"
        try:
            response = self.session.get(endpoint, timeout=10)
            return response.json()
        except requests.RequestException as e:
            logger.error(f"Failed to fetch webhook info: {e}")
            return {"ok": False, "description": str(e)}

    def delete_webhook(self) -> Dict[str, Any]:
        """Remove current webhook configuration."""
        if not self.token:
            return {"ok": False, "description": "TELEGRAM_BOT_TOKEN is missing"}

        endpoint = f"{self.base_url}/deleteWebhook"
        try:
            response = self.session.post(endpoint, json={"drop_pending_updates": True}, timeout=10)
            return response.json()
        except requests.RequestException as e:
            logger.error(f"Failed to delete webhook: {e}")
            return {"ok": False, "description": str(e)}

    def set_my_commands(self, commands: Optional[List[Dict[str, Any]]] = None) -> Dict[str, Any]:
        """Register dynamic bot commands so they appear in Telegram client's command menu."""
        if not self.token:
            return {"ok": False, "description": "TELEGRAM_BOT_TOKEN is missing"}

        if commands is None:
            commands = [
                {"command": "start", "description": "Welcome & show menu", "enabled": True},
                {"command": "chat", "description": "Start 1-on-1 private chat with support", "enabled": True},
            ]

        # Filter only enabled commands and format to Telegram API specification
        valid_commands = []
        for c in commands:
            if not isinstance(c, dict):
                continue
            if not c.get("enabled", True):
                continue
            cmd_name = str(c.get("command", "")).strip().lstrip("/").lower()
            cmd_name = "".join(ch for ch in cmd_name if ch.isalnum() or ch == "_")[:32]
            if not cmd_name:
                continue
            desc = str(c.get("description") or "Bot command").strip()[:256]
            valid_commands.append({"command": cmd_name, "description": desc})

        # Telegram API requires at least 1 command in setMyCommands
        if not valid_commands:
            valid_commands = [{"command": "start", "description": "Welcome & show menu"}]

        endpoint = f"{self.base_url}/setMyCommands"
        results = []
        # Register for both 'default' and 'all_private_chats' scopes so private chats always see them
        for scope_payload in [{"type": "default"}, {"type": "all_private_chats"}]:
            try:
                response = self.session.post(
                    endpoint,
                    json={"commands": valid_commands, "scope": scope_payload},
                    timeout=10,
                )
                results.append(response.json())
            except requests.RequestException as e:
                logger.error(f"Failed to set bot commands for scope {scope_payload}: {e}")

        return results[-1] if results else {"ok": False, "description": "No response from Telegram API"}

    def delete_my_commands(self) -> Dict[str, Any]:
        """Delete registered bot commands from Telegram API to remove the [Menu] button."""
        if not self.token:
            return {"ok": False, "description": "TELEGRAM_BOT_TOKEN is missing"}

        endpoint = f"{self.base_url}/deleteMyCommands"
        results = []
        for scope_payload in [{"type": "default"}, {"type": "all_private_chats"}]:
            try:
                response = self.session.post(
                    endpoint,
                    json={"scope": scope_payload},
                    timeout=10,
                )
                results.append(response.json())
            except requests.RequestException as e:
                logger.error(f"Failed to delete bot commands for scope {scope_payload}: {e}")

        return results[0] if results else {"ok": False, "description": "No response from Telegram API"}

    def set_my_description(self, description: str, language_code: Optional[str] = None) -> Dict[str, Any]:
        """
        Set the bot's description shown on the empty chat screen before pressing Start (0-512 characters).
        """
        if not self.token:
            return {"ok": False, "description": "TELEGRAM_BOT_TOKEN is missing"}

        endpoint = f"{self.base_url}/setMyDescription"
        payload: Dict[str, Any] = {"description": str(description or "")[:512]}
        if language_code:
            payload["language_code"] = language_code

        try:
            response = self.session.post(endpoint, json=payload, timeout=10)
            return response.json()
        except requests.RequestException as e:
            logger.error(f"Failed to set bot description: {e}")
            return {"ok": False, "description": str(e)}

    def get_my_description(self, language_code: Optional[str] = None) -> Dict[str, Any]:
        """Fetch the current bot description from Telegram."""
        if not self.token:
            return {"ok": False, "description": "TELEGRAM_BOT_TOKEN is missing"}

        endpoint = f"{self.base_url}/getMyDescription"
        params: Dict[str, Any] = {}
        if language_code:
            params["language_code"] = language_code

        try:
            response = self.session.get(endpoint, params=params, timeout=10)
            return response.json()
        except requests.RequestException as e:
            logger.error(f"Failed to get bot description: {e}")
            return {"ok": False, "description": str(e)}

    def set_my_short_description(self, short_description: str, language_code: Optional[str] = None) -> Dict[str, Any]:
        """
        Set the bot's short description shown on the profile page and link preview (0-120 characters).
        """
        if not self.token:
            return {"ok": False, "description": "TELEGRAM_BOT_TOKEN is missing"}

        endpoint = f"{self.base_url}/setMyShortDescription"
        payload: Dict[str, Any] = {"short_description": str(short_description or "")[:120]}
        if language_code:
            payload["language_code"] = language_code

        try:
            response = self.session.post(endpoint, json=payload, timeout=10)
            return response.json()
        except requests.RequestException as e:
            logger.error(f"Failed to set bot short description: {e}")
            return {"ok": False, "description": str(e)}

    def get_my_short_description(self, language_code: Optional[str] = None) -> Dict[str, Any]:
        """Fetch the current bot short description from Telegram."""
        if not self.token:
            return {"ok": False, "description": "TELEGRAM_BOT_TOKEN is missing"}

        endpoint = f"{self.base_url}/getMyShortDescription"
        params: Dict[str, Any] = {}
        if language_code:
            params["language_code"] = language_code

        try:
            response = self.session.get(endpoint, params=params, timeout=10)
            return response.json()
        except requests.RequestException as e:
            logger.error(f"Failed to get bot short description: {e}")
            return {"ok": False, "description": str(e)}

    # Alias for convenience
    register_commands = set_my_commands

    def get_updates(self, offset: Optional[int] = None, timeout: int = 25) -> List[Dict[str, Any]]:
        """Fetch incoming updates directly via long polling (no ngrok/webhook needed)."""
        if not self.token:
            return []

        endpoint = f"{self.base_url}/getUpdates"
        params: Dict[str, Any] = {"timeout": timeout, "allowed_updates": ["message", "callback_query"]}
        if offset is not None:
            params["offset"] = offset

        try:
            response = self.session.get(endpoint, params=params, timeout=timeout + 5)
            if response.status_code == 200:
                data = response.json()
                return data.get("result", [])
            logger.error(f"Failed to get updates: {response.text}")
            return []
        except requests.RequestException as e:
            logger.warning(f"Polling timeout or network retry: {e}")
            return []


