"""Gemini Omni 1.1 Video and Multimodal Audio Engine."""

import hashlib
import os
import re
import time
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Tuple
from omni_director.config import DirectorConfig
from omni_director.schemas import MasterProductionBible, ScenePromptSpec, StorytellingMode
from omni_director.tools.prompt_auditor import compile_clean_omni_prompt

_TERMINAL_INTERACTION_STATUSES = frozenset({
    "completed",
    "succeeded",
    "done",
    "failed",
    "error",
    "cancelled",
    "canceled",
})

_REFERENCE_IMAGE_MIME_TYPES: Dict[str, str] = {
    ".svg": "image/svg+xml",
    ".png": "image/png",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".webp": "image/webp",
}

_TRANSIENT_HTTP_CODES = frozenset({429, 503})
_TRANSIENT_ERROR_PATTERN = re.compile(
    r"\b(?:429|503)\b|resource[_\s-]?exhausted|too many requests|service unavailable|rate[_\s-]?limit",
    re.IGNORECASE,
)


def _detect_reference_image_mime(ref_path: Path) -> str:
    """Resolves MIME type case-insensitively for supported reference plate formats."""
    return _REFERENCE_IMAGE_MIME_TYPES.get(ref_path.suffix.lower(), "image/png")


def _is_transient_render_error(exc: Exception) -> bool:
    """Returns True when an SDK or HTTP exception reflects a transient 429/503 condition."""
    for attr in ("status_code", "code", "http_status"):
        val = getattr(exc, attr, None)
        if isinstance(val, int) and val in _TRANSIENT_HTTP_CODES:
            return True
        if isinstance(val, str) and val.strip() in ("429", "503"):
            return True
    return bool(_TRANSIENT_ERROR_PATTERN.search(str(exc)))


def _call_with_exponential_backoff(
    fn: Callable[[], Any],
    *,
    max_retries: int = 3,
    base_backoff_sec: float = 0.5,
    max_backoff_sec: float = 8.0,
    sleeper: Callable[[float], None] = time.sleep,
) -> Tuple[Any, int]:
    """Executes fn with bounded exponential backoff on transient 429/503 failures."""
    retries_used = 0
    bounded_max = max(0, int(max_retries))
    while True:
        try:
            return fn(), retries_used
        except Exception as exc:
            if retries_used >= bounded_max or not _is_transient_render_error(exc):
                raise
            delay = min(max_backoff_sec, max(0.0, float(base_backoff_sec)) * (2 ** retries_used))
            retries_used += 1
            if delay > 0:
                sleeper(delay)


def _get_attr_or_key(obj: Any, key: str, default: Any = None) -> Any:
    if obj is None:
        return default
    if isinstance(obj, dict):
        return obj.get(key, default)
    return getattr(obj, key, default)


def _extract_interaction_media(
    interaction: Any,
    default_end_frame_path: str,
) -> Tuple[Optional[str], str]:
    """Extracts rendered_video_uri and end_frame_path from a GenAI interaction object."""
    rendered_video_uri: Optional[str] = None
    for key in ("rendered_video_uri", "video_uri", "media_uri", "uri"):
        val = _get_attr_or_key(interaction, key)
        if val:
            rendered_video_uri = str(val)
            break

    end_frame_path = str(
        _get_attr_or_key(interaction, "end_frame_path")
        or _get_attr_or_key(interaction, "end_frame_uri")
        or ""
    ).strip()

    outputs = _get_attr_or_key(interaction, "outputs") or []
    if isinstance(outputs, (list, tuple)):
        for item in outputs:
            mime = str(_get_attr_or_key(item, "mime_type", "") or "").lower()
            item_type = str(_get_attr_or_key(item, "type", "") or "").lower()
            item_uri = (
                _get_attr_or_key(item, "video_uri")
                or _get_attr_or_key(item, "file_uri")
                or _get_attr_or_key(item, "uri")
                or _get_attr_or_key(_get_attr_or_key(item, "file"), "uri")
            )
            if not rendered_video_uri and item_uri and (
                mime.startswith("video/") or item_type in ("video", "file", "media") or not mime.startswith("image/")
            ):
                rendered_video_uri = str(item_uri)
            if not end_frame_path:
                ef_val = _get_attr_or_key(item, "end_frame_path") or _get_attr_or_key(item, "end_frame_uri")
                if ef_val:
                    end_frame_path = str(ef_val)
                elif item_uri and (mime.startswith("image/") or item_type == "image"):
                    end_frame_path = str(item_uri)

    return rendered_video_uri, (end_frame_path or default_end_frame_path)


def _deterministic_scene_seed(scene: ScenePromptSpec, take_tag: str = "") -> int:
    prompt_text = (
        str(getattr(scene, "omni_prose_prompt", "") or "").strip()
        or str(getattr(scene, "scene_title", f"Scene {scene.scene_index}") or f"Scene {scene.scene_index}")
    )
    digest = hashlib.sha256(f"{prompt_text}:{scene.scene_index}:{take_tag}".encode("utf-8")).hexdigest()[:8]
    return (int(digest, 16) % 2_147_483_646) + 1


class GeminiOmniVideoEngine:
    """Video and synchronized diegetic audio generation engine powered by Gemini Omni 1.1.

    Invokes `client.interactions.create(model=config.video_model, ...)` with native
    support for:
    - Mode A: Parallel multi-scene cuts binding up to 3 Nano Banana reference images
    - Mode B: Sequential +10s scene extensions chaining previous_interaction_id up to 40s
    - Dry-run simulation for instant zero-credit verification
    """

    def __init__(self, config: Optional[DirectorConfig] = None):
        self.config = config or DirectorConfig()

    def _resolve_scene_render_params(
        self,
        scene: ScenePromptSpec,
        bible: MasterProductionBible,
        promote_take: Optional[Dict[int, str]] = None,
    ) -> Dict[str, Any]:
        """Resolves seed, selected_take_id, end_frame_path, and previous_interaction_id."""
        sc_idx = int(getattr(scene, "scene_index", 1) or 1)
        job_spec = getattr(scene, "render_job_spec", None)
        if job_spec is None:
            master_jobs = getattr(bible, "master_render_jobs", None)
            for job in list(getattr(master_jobs, "jobs", None) or []):
                if int(getattr(job, "scene_index", 0) or 0) == sc_idx:
                    job_spec = job
                    break

        promoted_override = (promote_take or {}).get(sc_idx)
        selected_take_id: Optional[str] = None
        seed: Optional[int] = None

        if promoted_override:
            selected_take_id = str(promoted_override)
            if job_spec is not None:
                for sc in list(getattr(job_spec, "take_scorecards", None) or []):
                    if getattr(sc, "take_id", None) == selected_take_id:
                        seed = int(sc.seed)
                        break
            if seed is None:
                comp_spec = getattr(scene, "compute_estimate_spec", None)
                for tv in list(getattr(comp_spec, "takes", None) or []):
                    if getattr(tv, "take_id", None) == selected_take_id:
                        seed = int(tv.seed)
                        break
            if seed is None:
                seed = _deterministic_scene_seed(scene, take_tag=selected_take_id)
        elif job_spec is not None:
            selected_take_id = str(job_spec.selected_take_id)
            seed = int(job_spec.seed)
        else:
            selected_take_id = f"SC{sc_idx:02d}_T1"
            seed = _deterministic_scene_seed(scene, take_tag=selected_take_id)

        end_frame_path = (
            str(getattr(job_spec, "end_frame_path", "") or "")
            if job_spec is not None
            else ""
        ) or f"End_Frame_{sc_idx:02d}.png"
        prev_inter_override = (
            getattr(job_spec, "previous_interaction_id", None)
            if job_spec is not None
            else None
        )
        return {
            "seed": seed,
            "selected_take_id": selected_take_id,
            "end_frame_path": end_frame_path,
            "previous_interaction_id": prev_inter_override,
        }

    def render_production_scenes(
        self,
        bible: MasterProductionBible,
        reference_plate_paths: Optional[Dict[str, str]] = None,
        scene_filter: Optional[List[int]] = None,
        promote_take: Optional[Dict[int, str]] = None,
        poll_max_attempts: int = 3,
        poll_interval_sec: float = 1.0,
        sleep_fn: Optional[Callable[[float], None]] = None,
    ) -> List[Dict[str, Any]]:
        """Renders video scenes according to the MasterProductionBible and storytelling mode."""
        if not self.config.dry_run:
            client_review = getattr(bible, "master_client_review", None) or getattr(bible, "client_review", None)
            if client_review is not None and getattr(client_review, "ready_for_live_render", True) is False:
                scenes = [
                    s for s in list(getattr(bible, "scenes", None) or [])
                    if scene_filter is None or s.scene_index in scene_filter
                ]
                if not scenes:
                    return [{
                        "scene_index": 0,
                        "status": "blocked_by_client_review",
                        "reason": "Client review signoff gate not cleared (ready_for_live_render=False).",
                    }]
                return [
                    {
                        "scene_index": scene.scene_index,
                        "scene_title": scene.scene_title,
                        "status": "blocked_by_client_review",
                        "reason": "Client review signoff gate not cleared (ready_for_live_render=False).",
                    }
                    for scene in scenes
                ]

        if self.config.dry_run or not self.config.api_key:
            fallback_reason = (
                "missing_api_key"
                if (not self.config.dry_run and not self.config.api_key)
                else None
            )
            return self._simulate_dry_run_render(
                bible,
                reference_plate_paths,
                scene_filter=scene_filter,
                promote_take=promote_take,
                fallback_reason=fallback_reason,
            )

        return self._execute_live_omni_render(
            bible,
            reference_plate_paths,
            scene_filter=scene_filter,
            promote_take=promote_take,
            poll_max_attempts=poll_max_attempts,
            poll_interval_sec=poll_interval_sec,
            sleep_fn=sleep_fn,
        )

    def _simulate_dry_run_render(
        self,
        bible: MasterProductionBible,
        reference_plate_paths: Optional[Dict[str, str]] = None,
        scene_filter: Optional[List[int]] = None,
        promote_take: Optional[Dict[int, str]] = None,
        fallback_reason: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        """Simulates Omni 1.1 video interaction calls in dry-run mode."""
        results: List[Dict[str, Any]] = []
        prev_interaction_id: Optional[str] = None
        is_mode_b = bible.storytelling_mode == StorytellingMode.MODE_B_CONTINUOUS_CHAIN

        for scene in bible.scenes:
            params = self._resolve_scene_render_params(scene, bible, promote_take=promote_take)
            seed = int(params["seed"])
            interaction_id = f"omni-interact-{scene.scene_index}-{seed % 100000:05d}"
            effective_prev_id = prev_interaction_id or params["previous_interaction_id"]

            if scene_filter is not None and scene.scene_index not in scene_filter:
                if is_mode_b:
                    prev_interaction_id = interaction_id
                continue

            bound_references = []
            if reference_plate_paths:
                for tag, path in reference_plate_paths.items():
                    if tag.startswith("<image_"):
                        bound_references.append({"tag": tag, "source": path})

            record: Dict[str, Any] = {
                "scene_index": scene.scene_index,
                "scene_title": scene.scene_title,
                "timestamp_range": scene.timestamp_range,
                "interaction_id": interaction_id,
                "status": "dry-run-completed",
                "model": self.config.video_model,
                "resolution": "720p",
                "fps": 24,
                "mode": bible.storytelling_mode.value,
                "seed": seed,
                "selected_take_id": params["selected_take_id"],
                "end_frame_path": params["end_frame_path"],
                "bound_references": bound_references[:3],
                "clean_prose_prompt": compile_clean_omni_prompt(scene.omni_prose_prompt),
                "diegetic_audio_synced": True,
                "mock_video_url": f"file:///outputs/rendered_scene_{scene.scene_index}.mp4"
            }
            if fallback_reason:
                record["fallback_reason"] = fallback_reason

            if is_mode_b:
                record["previous_interaction_id"] = effective_prev_id
                prev_interaction_id = interaction_id

            results.append(record)

        return results

    def _execute_live_omni_render(
        self,
        bible: MasterProductionBible,
        reference_plate_paths: Optional[Dict[str, str]] = None,
        scene_filter: Optional[List[int]] = None,
        promote_take: Optional[Dict[int, str]] = None,
        poll_max_attempts: int = 3,
        poll_interval_sec: float = 1.0,
        sleep_fn: Optional[Callable[[float], None]] = None,
        client: Optional[Any] = None,
        max_transient_retries: int = 3,
        retry_backoff_sec: float = 0.5,
    ) -> List[Dict[str, Any]]:
        """Invokes Google GenAI SDK client.interactions.create with bounded polling and 429/503 backoff."""
        if client is None:
            try:
                from google import genai
                client = genai.Client(api_key=self.config.api_key)
            except Exception:
                # Fall back gracefully to simulation if SDK connection fails
                return self._simulate_dry_run_render(
                    bible,
                    reference_plate_paths,
                    scene_filter=scene_filter,
                    promote_take=promote_take,
                    fallback_reason="sdk_client_init_failed",
                )

        results: List[Dict[str, Any]] = []
        prev_interaction_id: Optional[str] = None
        is_mode_b = bible.storytelling_mode == StorytellingMode.MODE_B_CONTINUOUS_CHAIN
        sleeper = sleep_fn or time.sleep

        for scene in bible.scenes:
            params = self._resolve_scene_render_params(scene, bible, promote_take=promote_take)
            seed = int(params["seed"])
            effective_prev_id = prev_interaction_id or params["previous_interaction_id"]

            if scene_filter is not None and scene.scene_index not in scene_filter:
                if is_mode_b:
                    prev_interaction_id = f"omni-interact-{scene.scene_index}-{seed % 100000:05d}"
                continue

            try:
                bound_references: List[Dict[str, str]] = []
                contents: List[Any] = []
                if reference_plate_paths:
                    from google.genai import types
                    for tag in ["<image_1>", "<image_2>", "<image_3>"]:
                        path_str = reference_plate_paths.get(tag)
                        if path_str and Path(path_str).exists():
                            ref_path = Path(path_str)
                            mime = _detect_reference_image_mime(ref_path)
                            part = types.Part.from_bytes(data=ref_path.read_bytes(), mime_type=mime)
                            contents.append(part)
                            bound_references.append({"tag": tag, "source": str(ref_path)})

                clean_prompt = compile_clean_omni_prompt(scene.omni_prose_prompt)
                contents.append(clean_prompt)
                kwargs: Dict[str, Any] = {
                    "model": self.config.video_model,
                    "input": contents if bound_references else clean_prompt,
                    "seed": seed,
                }
                if is_mode_b and effective_prev_id:
                    kwargs["previous_interaction_id"] = effective_prev_id

                interaction, transient_retries = _call_with_exponential_backoff(
                    lambda: client.interactions.create(**kwargs),
                    max_retries=max_transient_retries,
                    base_backoff_sec=retry_backoff_sec,
                    sleeper=sleeper,
                )
                interaction_id = str(_get_attr_or_key(interaction, "id") or f"live-{scene.scene_index}")
                raw_status = str(_get_attr_or_key(interaction, "status", "") or "").strip().lower()

                poll_attempts = 0
                if (
                    raw_status
                    and raw_status not in _TERMINAL_INTERACTION_STATUSES
                    and hasattr(getattr(client, "interactions", None), "get")
                ):
                    for _ in range(max(0, int(poll_max_attempts))):
                        if poll_interval_sec > 0:
                            sleeper(poll_interval_sec)
                        poll_attempts += 1
                        interaction, poll_retries = _call_with_exponential_backoff(
                            lambda: client.interactions.get(interaction_id),
                            max_retries=max_transient_retries,
                            base_backoff_sec=retry_backoff_sec,
                            sleeper=sleeper,
                        )
                        transient_retries += poll_retries
                        raw_status = str(_get_attr_or_key(interaction, "status", "") or "").strip().lower()
                        if raw_status in _TERMINAL_INTERACTION_STATUSES:
                            break

                rendered_video_uri, resolved_end_frame_path = _extract_interaction_media(
                    interaction,
                    params["end_frame_path"],
                )
                record: Dict[str, Any] = {
                    "scene_index": scene.scene_index,
                    "interaction_id": interaction_id,
                    "status": raw_status or "submitted",
                    "model": self.config.video_model,
                    "mode": bible.storytelling_mode.value,
                    "seed": seed,
                    "selected_take_id": params["selected_take_id"],
                    "end_frame_path": resolved_end_frame_path,
                    "rendered_video_uri": rendered_video_uri,
                    "poll_attempts": poll_attempts,
                    "transient_retries": transient_retries,
                    "clean_prose_prompt": clean_prompt,
                    "bound_references": bound_references[:3],
                }
                if is_mode_b:
                    record["previous_interaction_id"] = effective_prev_id
                results.append(record)
                prev_interaction_id = interaction_id
            except Exception as e:
                results.append({
                    "scene_index": scene.scene_index,
                    "status": "error",
                    "seed": seed,
                    "selected_take_id": params["selected_take_id"],
                    "end_frame_path": params["end_frame_path"],
                    "error_message": str(e),
                })

        return results
