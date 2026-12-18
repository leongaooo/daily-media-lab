"""Resolve installed baselines and verify the editorial and audiovisual inputs."""

from dataclasses import dataclass
import hashlib
import json
from pathlib import Path
import re

from daily_editorial import validate_plan
from episode import (
    baseline_snapshot,
    file_identity,
    read_json,
    validate_animatic_receipt,
    validate_package,
    verify_identity,
)

ASSETS = Path(__file__).resolve().parents[1] / "assets"
BASELINE_NAME = "production-baseline.json"
ACTIVE_NAME = "active-production-baseline.json"
CANDIDATE_NAME = "production-baseline.showreel-candidate.json"
IDC_INLINE_CANDIDATE = "production-baseline.idc-inline-candidate.json"
IDC_INLINE = "inline"
IDC_FIRST_SENTENCE_LIMIT_SECONDS = 5
SHA256 = re.compile(r"[0-9a-f]{64}")


@dataclass(frozen=True)
class Baseline:
    path: Path
    sha256: str
    document: dict
    selected_by: str

    @property
    def asset_directory(self):
        # Archived baselines keep resolving the same trusted policies as before.
        if self.path.parent.name == "baseline-history":
            return self.path.parent.parent
        return self.path.parent

    def identity(self):
        return {
            "version": self.document["version"],
            "sha256": self.sha256,
            "selected_by": self.selected_by,
        }


def resolve_baseline(explicit=None, checksum=None):
    """Resolve a single installed baseline or a hash-pinned revalidation candidate."""
    expected_path = (ASSETS / BASELINE_NAME).resolve()
    if explicit is None:
        pointer = ASSETS / ACTIVE_NAME
        if not pointer.is_file():
            raise ValueError("The production baseline has not been activated")
        active = read_json(pointer)
        if active.get("schema_version") != 1:
            raise ValueError("Invalid active production baseline pointer")
        checksum = active.get("sha256")
    else:
        allowed = {
            expected_path,
            (ASSETS / CANDIDATE_NAME).resolve(),
            (ASSETS / IDC_INLINE_CANDIDATE).resolve(),
        }
        # A pinned historical replay is restricted to this skill's own archive.
        if isinstance(checksum, str) and SHA256.fullmatch(checksum):
            allowed.add(ASSETS.resolve() / "baseline-history" / f"{checksum}.json")
        expected_path = explicit.resolve()
        if expected_path not in allowed:
            raise ValueError("Candidate must be a baseline bundled with this entry")

    if not isinstance(checksum, str) or not SHA256.fullmatch(checksum):
        raise ValueError("A SHA-256 pin is required for the production baseline")
    raw = expected_path.read_bytes()

    if hashlib.sha256(raw).hexdigest() != checksum:
        raise ValueError("Production baseline checksum mismatch")
    baseline = json.loads(raw.decode("utf-8-sig"))
    version = baseline.get("version")
    if (
        baseline.get("schema_version") != 1
        or not isinstance(version, str)
        or not version
    ):
        raise ValueError("Unsupported production baseline version")
    if explicit is None and active.get("version") != version:
        raise ValueError("Active production baseline version differs from the payload")
    if baseline.get("frame") != {"width": 1920, "height": 1080, "fps": 24}:
        raise ValueError("Unsupported production frame contract")
    captions = baseline["captions"]
    if captions["consumer"] != "bottom_rail" or captions["y"] != [904, 1080]:
        raise ValueError("Unsupported production caption rail")
    if captions["max_visible_characters"] <= 0 or captions["max_seconds"] <= 0:
        raise ValueError("Production caption limits must be positive")
    if baseline["visual"] != {"consumer": "narrative_v1", "require_claim_links": True}:
        raise ValueError("Unsupported production visual consumer")
    if baseline.get("composition_engine", "remotion_editorial") not in (
        "remotion_editorial",
        "motion_showreel",
    ):
        raise ValueError("Unsupported production composition engine")
    voice = baseline["voice"]
    if (voice["id"], voice["backend"]) != ("b-male-v1", "qwen-b-icl-v1"):
        raise ValueError("Production only supports the B narration profile")
    if voice["playback_rate"] != 1.0 or voice.get("alternatives"):
        raise ValueError("Production expects one voice and final playback at 1.0")
    if type(baseline.get("idc_bookends", False)) is not bool:
        raise ValueError("Invalid IDC bookend baseline setting")
    if "idc_bookend_visuals" in baseline and (
        not baseline.get("idc_bookends")
        or baseline["idc_bookend_visuals"] != "sealed_assets"
    ):
        raise ValueError("Invalid IDC bookend visual policy")
    if "idc_editorial" in baseline and (
        baseline["idc_editorial"] != IDC_INLINE or baseline.get("idc_bookends")
    ):
        raise ValueError("Invalid IDC inline editorial policy")
    if "idc_inline_tail" in baseline and (
        baseline.get("idc_editorial") != IDC_INLINE
        or baseline["idc_inline_tail"] != "centered"
    ):
        raise ValueError("Invalid IDC inline tail policy")
    return Baseline(
        expected_path, checksum, baseline, "active" if explicit is None else "candidate"
    )


@dataclass(frozen=True)
class Editorial:
    episode: dict
    identity: dict
    plan: dict
    packages: list
    evidence: dict
    claims: dict

    def binding(self):
        return {
            "episode": {
                **self.identity,
                "episode_id": self.episode["episode_id"],
                "revision": self.episode["revision"],
            },
            "plan": {**self.episode["editorial_plan"], "plan_id": self.plan["plan_id"]},
            "packages": self.packages,
            "evidence_ids": sorted(self.evidence),
        }


def read_editorial(episode_path):
    """Trust only the plan and evidence pack already registered by the episode."""
    identity = file_identity(episode_path)
    episode = read_json(episode_path)
    if episode.get("schema_version") != 1 or type(episode.get("revision")) is not int:
        raise ValueError("Invalid episode identity")
    plan_receipt = episode.get("editorial_plan")
    if not plan_receipt:
        raise ValueError("Episode has no registered editorial plan")
    verify_identity(plan_receipt)
    plan = validate_plan(read_json(plan_receipt["path"]))
    if plan["episode_id"] != episode["episode_id"]:
        raise ValueError("Editorial plan belongs to a different episode")

    evidence, claims, packages = {}, {}, episode["packages"]
    if not packages:
        raise ValueError("Episode must register at least one editorial package")
    for receipt in packages:
        verify_identity({key: receipt[key] for key in ("path", "bytes", "sha256")})
        package = validate_package(read_json(receipt["path"]))
        if (receipt["package_id"], receipt["domain"]) != (
            package["package_id"],
            package["domain"],
        ):
            raise ValueError(
                "Editorial package receipt disagrees with package identity"
            )
        for item in package["news"]:
            for source in item["evidence"]:
                key = source["evidence_id"]
                if key in evidence:
                    raise ValueError(f"Duplicate episode evidence ID: {key}")
                evidence[key] = source
            for claim in item["claims"]:
                key = claim["claim_id"]
                if key in claims:
                    raise ValueError(f"Duplicate episode claim ID: {key}")
                claims[key] = set(claim["evidence_ids"])
    package_ids = [item["package_id"] for item in packages]
    if sorted(plan["editorial_package_ids"]) != sorted(set(package_ids)):
        raise ValueError("Editorial plan package IDs differ from the episode")
    if sorted(plan["evidence_ids"]) != sorted(evidence):
        raise ValueError(
            "Editorial plan evidence IDs differ from the registered packages"
        )
    return Editorial(episode, identity, plan, packages, evidence, claims)


def require_sources(project, editorial):
    sources = project.get("sources", [])
    source_urls = {item["id"]: item["url"] for item in sources}
    if len(source_urls) != len(sources) or source_urls != {
        key: record["url"] for key, record in editorial.evidence.items()
    }:
        raise ValueError(
            "Production project evidence IDs or URLs do not match the episode"
        )


def require_caption_text(scenes, baseline):
    limit = baseline.document["captions"]["max_visible_characters"]
    for number, segment in enumerate(
        (segment for scene in scenes for segment in scene["segments"]), start=1
    ):
        text = segment["text"]
        if not isinstance(text, str) or not text.strip() or "\n" in text:
            raise ValueError(f"Cue {number} must contain one semantic caption unit")
        if len("".join(text.split())) > limit:
            raise ValueError(f"Cue {number} exceeds {limit} visible characters")


def same_visual_baseline(preview, baseline):
    if preview["baseline"]["sha256"] == baseline.sha256:
        return True
    if not baseline.document.get("idc_bookends"):
        return False
    # The new packaging occurs after the reviewed body. Other policy changes
    # still require a preview under the selected baseline.
    old = read_json(baseline_snapshot(preview["baseline"]))
    packaging_keys = {
        "version",
        "idc_bookends",
        "idc_bookend_visuals",
        "composition_engine",
    }
    return {key: value for key, value in old.items() if key not in packaging_keys} == {
        key: value
        for key, value in baseline.document.items()
        if key not in packaging_keys
    }


def verify_visual_refinement(
    project,
    root,
    editorial,
    manifest,
    manifest_base,
    voice,
    baseline,
    *,
    require_director_review=False,
):
    """Bind the IDC visual choices to source files and an encoded voiced preview."""
    plan = project.get("visual_refinement")
    if plan is None and not any(
        package["domain"] == "idc" for package in editorial.packages
    ):
        return None
    if not isinstance(plan, dict) or not isinstance(plan.get("shots"), list):
        raise ValueError("Visual refinement needs reviewed 2D and 3D shot choices")
    reason = plan.get("three_d_omission_reason")
    if reason is not None and (not isinstance(reason, str) or not reason.strip()):
        raise ValueError("Explain the editorial reason for omitting 3D")
    receipt_name = project.get("animatic_review_receipt")
    if not isinstance(receipt_name, str) or not receipt_name.strip():
        raise ValueError("Visual refinement requires a voiced animatic_review_receipt")
    receipt_path = root / receipt_name
    preview = validate_animatic_receipt(receipt_path, editorial.episode["episode_id"])
    if (
        preview["visual_path"] != "narrative_v1"
        or preview["voice_window"]["source"]["sha256"] != voice["sha256"]
        or not same_visual_baseline(preview, baseline)
    ):
        raise ValueError(
            "Visual refinement preview must use the selected baseline, narrative and frozen voice"
        )
    preview_path = Path(preview["project"]["path"])
    preview_project = read_json(preview_path)
    from narrative_media import frame_paths

    preview_manifest_path = preview_path.parent / preview_project["narrative_manifest"]
    preview_manifest = read_json(preview_manifest_path)
    preview_base = preview_manifest_path.parent
    preview_validation = read_json(preview["validation"]["path"])
    encoded_masters = preview_validation.get("sealed_masters", {})
    if encoded_masters.get("manifest") != file_identity(preview_manifest_path):
        raise ValueError("Voiced preview must bind the manifest consumed in the encode")
    preview_offset = round(
        preview["voice_window"]["start_sample"] * 24 / voice["sample_rate"]
    )
    preview_motion = read_json(preview["motion_report"]["path"])
    rendered_ranges = {
        shot["shot_id"]: (shot["start_frame"], shot["end_frame"])
        for shot in preview_motion["narrative_shots"]
    }
    preview_shots = {shot["shot_id"]: shot for shot in preview_manifest["shots"]}
    observed = {item["shot_id"] for item in preview["observations"]}
    delivery_shots = {shot["shot_id"]: shot for shot in manifest["shots"]}
    modes = set()
    seen = set()
    checked_frames = set()
    for choice in plan["shots"]:
        if not isinstance(choice, dict):
            raise ValueError("Visual refinement choices must be shot records")
        shot_id, mode = choice.get("shot_id"), choice.get("mode")
        asset = choice.get("asset")
        if (
            not isinstance(shot_id, str)
            or mode not in ("2d", "3d")
            or not isinstance(asset, str)
            or not asset
            or (shot_id, mode) in seen
        ):
            raise ValueError(
                "Each visual refinement choice needs a unique shot, mode and asset"
            )
        if (
            shot_id not in observed
            or shot_id not in delivery_shots
            or shot_id not in preview_shots
        ):
            raise ValueError(
                f"Visual refinement shot {shot_id} must be observed in the voiced preview and used in delivery"
            )
        delivery = delivery_shots[shot_id]
        sampled = preview_shots[shot_id]
        delivery_assets = {
            item["path"]: item["sha256"]
            for item in [delivery["source"], *delivery["dependencies"]]
        }
        preview_assets = {
            item["sha256"] for item in [sampled["source"], *sampled["dependencies"]]
        }
        extension = Path(asset).suffix.lower()
        valid_extensions = (
            {".svg", ".tsx", ".jsx", ".py"} if mode == "2d" else {".blend"}
        )
        if (
            extension not in valid_extensions
            or delivery_assets.get(asset) not in preview_assets
        ):
            raise ValueError(
                f"Visual refinement shot {shot_id} needs a shared editable {mode} source"
            )
        if mode == "3d" and asset != delivery["source"]["path"]:
            raise ValueError(
                f"Visual refinement shot {shot_id} must use Blender as its 3D source"
            )
        if shot_id not in checked_frames:
            if rendered_ranges.get(shot_id) != (
                sampled["start_frame"],
                sampled["end_frame"],
            ):
                raise ValueError(
                    f"Voiced preview did not render the planned range for {shot_id}"
                )
            first = preview_offset + sampled["start_frame"] - delivery["start_frame"]
            last = preview_offset + sampled["end_frame"] - delivery["start_frame"]
            delivery_frames = frame_paths(delivery, manifest_base)
            if not 0 <= first < last <= len(delivery_frames):
                raise ValueError(
                    f"Voiced preview range does not match delivery shot {shot_id}"
                )
            sampled_receipt = preview_base / sampled["receipt"]
            if encoded_masters.get("receipts", {}).get(shot_id) != file_identity(
                sampled_receipt
            ):
                raise ValueError(
                    f"Voiced preview seal changed after encoding for shot {shot_id}"
                )
            preview_hashes = read_json(sampled_receipt)["frames"]
            delivery_hashes = read_json(manifest_base / delivery["receipt"])["frames"]
            reviewed = [
                preview_hashes[path.relative_to(preview_base).as_posix()]
                for path in frame_paths(sampled, preview_base)
            ]
            planned = [
                delivery_hashes[path.relative_to(manifest_base).as_posix()]
                for path in delivery_frames[first:last]
            ]
            if reviewed != planned:
                raise ValueError(
                    f"Voiced preview uses different sealed pixels for shot {shot_id}"
                )
            checked_frames.add(shot_id)
        seen.add((shot_id, mode))
        modes.add(mode)
    if "2d" not in modes or ("3d" not in modes and reason is None):
        raise ValueError(
            "Visual refinement needs an observed 2D shot and an observed 3D shot or a specific editorial omission reason"
        )
    if "3d" in modes and reason is not None:
        raise ValueError("3D omission reason conflicts with a reviewed 3D shot")
    director = plan.get("director_review")
    if director is not None or require_director_review:
        verify_director_visual(
            director, preview, preview_shots, preview_base, seen, plan["shots"]
        )
    return {
        "animatic": file_identity(receipt_path),
        "preview": preview["preview"],
        "visual_path": preview["visual_path"],
        "shots": plan["shots"],
        "three_d_omission_reason": reason,
        **({"director_review": director} if director is not None else {}),
    }


def verify_director_visual(
    director, preview, preview_shots, preview_base, reviewed, choices
):
    """Bind the director's visible mechanism notes to the actual reviewed master frames."""
    if not isinstance(director, dict) or director.get("schema_version") != 1:
        raise ValueError("New IDC visual refinement needs a director_review")
    evidence_ids = director.get("evidence_ids")
    if (
        not isinstance(evidence_ids, list)
        or not evidence_ids
        or not all(isinstance(item, str) and item for item in evidence_ids)
        or not set(evidence_ids) <= set(preview["scope"]["evidence_ids"])
    ):
        raise ValueError("Director review needs evidence IDs from the voiced preview")
    kind = director.get("kind")
    if kind == "source_only":
        reason = director.get("reason")
        if (
            not isinstance(reason, str)
            or not reason.strip()
            or director.get("demonstrations")
        ):
            raise ValueError(
                "Source-only visual needs a reason bounded by the available evidence"
            )
        return
    demonstrations = director.get("demonstrations")
    if (
        kind != "mechanism"
        or not isinstance(demonstrations, list)
        or not demonstrations
    ):
        raise ValueError("The supported mechanism needs a demonstrated visual change")
    from narrative_media import frame_paths

    used_assets = {(item["shot_id"], item["mode"]): item["asset"] for item in choices}
    for entry in demonstrations:
        if not isinstance(entry, dict):
            raise ValueError("Director demonstrations must be objects")
        key = (entry["shot_id"], entry["mode"])
        if key not in reviewed or entry.get("asset") != used_assets[key]:
            raise ValueError(
                "A demonstration must use an editable asset reviewed in this shot"
            )
        required_text = ("reuse_reason", "subject", "trigger", "change", "result")
        if any(
            not isinstance(entry.get(field), str) or not entry[field].strip()
            for field in required_text
        ) or entry.get("material_use") not in {"created", "adapted", "reused"}:
            raise ValueError(
                "Describe the material choice and the visible subject, trigger, change and result"
            )
        shot = preview_shots[key[0]]
        shot_evidence = shot["facts"]["evidence_ids"]
        if not set(evidence_ids).intersection(shot_evidence):
            raise ValueError(
                "The demonstrated shot must show an evidenced relationship"
            )
        paths = frame_paths(shot, preview_base)
        hashes = read_json(preview_base / shot["receipt"])["frames"]
        frames = entry.get("frames", [])
        if not isinstance(frames, list) or len(frames) != 3:
            raise ValueError("Show the subject before, during, and after the change")
        previous_frame = shot["start_frame"] - 1
        pixels = set()
        for frame in frames:
            index = frame.get("index")
            if type(index) is not int or not previous_frame < index < shot["end_frame"]:
                raise ValueError(
                    "Demonstration frame indices must be ordered within the rendered shot"
                )
            path = paths[index - shot["start_frame"]]
            sealed_sha256 = hashes[path.relative_to(preview_base).as_posix()]
            source_frame = frame["sample"]
            verify_identity(source_frame)
            if source_frame["sha256"] != sealed_sha256:
                raise ValueError(
                    "Demonstration sample differs from the reviewed master frame"
                )
            pixels.add(sealed_sha256)
            previous_frame = index
        if len(pixels) != 3:
            raise ValueError("Demonstration must show three distinct sampled states")


def inline_editorial_timing(project, cues, packages, baseline):
    """Bind the editorial sentence marker to the frozen, sample-accurate cues."""
    if baseline.document.get("idc_editorial") != IDC_INLINE or not any(
        package["domain"] == "idc" for package in packages
    ):
        return None

    if "idc_bookends" in project:
        raise ValueError("IDC inline delivery cannot carry standalone idc_bookends")
    editorial = project.get("idc_editorial")
    if not isinstance(editorial, dict):
        raise ValueError("IDC inline delivery requires idc_editorial.first_sentence_end_cue")
    cue_number = editorial.get("first_sentence_end_cue")
    if type(cue_number) is not int or not 1 <= cue_number <= len(cues):
        raise ValueError("IDC first_sentence_end_cue must be a one-based frozen cue number")

    # Use the measured audio edge. Rounding to encoded frames can hide an overrun.
    end_seconds = cues[cue_number - 1]["audio_end"]
    if end_seconds > IDC_FIRST_SENTENCE_LIMIT_SECONDS:
        raise ValueError(
            f"IDC opening sentence ends at {end_seconds:.3f}s. "
            "Revise the opening to finish within 5 seconds at normal speed."
        )
    return {
        "mode": IDC_INLINE,
        "first_sentence_end_cue": cue_number,
        "first_sentence_end_seconds": end_seconds,
    }


def verify_delivery_inputs(project, project_path, editorial, baseline, *, new=False):
    """Run the same audio and narrative consumers used by the final composition."""
    from frozen_audio import load_final
    from narrative_media import validate_manifest

    if {"production_binding", "baseline_id", "baseline_version"} & project.keys():
        raise ValueError(
            "Production baseline is selected by the entry, not the project"
        )
    if project.get("narrative_version") != 1:
        raise ValueError("Production requires a sealed narrative/master consumer")
    if project.get("editorial", {}).get("captions", "bottom_rail") != "bottom_rail":
        raise ValueError("Production must render the bottom caption rail")
    require_sources(project, editorial)
    require_caption_text(project["scenes"], baseline)

    voice = project.get("voice", {})
    if voice.get("mode") != "external_final" or voice.get("playback_rate") != 1.0:
        raise ValueError(
            "Production requires explicitly frozen dry audio at 1.0 playback"
        )
    expected = baseline.document["voice"]
    processing = voice.get("processing_identity", {})
    if (
        processing.get("voice_id") != expected["id"]
        or processing.get("backend") != expected["backend"]
        or processing.get("playback", {}).get("speed") != expected["generation_speed"]
    ):
        raise ValueError(
            f"Final dry audio processing identity differs from selected voice {expected['id']}"
        )
    root = project_path.parent
    frozen_receipt_path = root / "audio/freeze-receipt.json"
    frozen_receipt = read_json(frozen_receipt_path)
    for key in ("sha256", "sample_rate", "samples", "channels", "processing_identity"):
        if frozen_receipt[key] != voice[key]:
            raise ValueError(
                f"Final dry audio does not match the generation receipt: {key}"
            )
    if new and "continuity_review" in frozen_receipt:
        review = frozen_receipt["continuity_review"]
        verify_identity(review)
        checked = read_json(review["path"])
        if (
            checked["wave"]["sha256"] != voice["sha256"]
            or checked["cues"]["sha256"]
            != file_identity(root / voice["cues"])["sha256"]
            or checked.get("listening") != "passed_1x"
        ):
            raise ValueError(
                "B continuity listening review differs from the frozen voice or cues"
            )
    duration, _, _, cues, _, _, audio = load_final(project, root)
    inline_editorial = inline_editorial_timing(
        project, cues, editorial.packages, baseline
    )
    max_seconds = baseline.document["captions"]["max_seconds"]
    for index, cue in enumerate(cues, start=1):
        if cue["end"] - cue["start"] > max_seconds:
            raise ValueError(f"Cue {index} exceeds the {max_seconds}s caption interval")
    if frozen_receipt["cue_count"] != len(cues):
        raise ValueError("Final cue count differs from the generation receipt")

    path = (root / project["narrative_manifest"]).resolve()
    manifest = read_json(path)
    fps = baseline.document["frame"]["fps"]
    validate_manifest(manifest, path.parent, round(duration * fps), check_frames=False)
    visual_review = verify_visual_refinement(
        project,
        root,
        editorial,
        manifest,
        path.parent,
        voice,
        baseline,
        require_director_review=new
        and any(package["domain"] == "idc" for package in editorial.packages),
    )
    for shot in manifest["shots"]:
        facts = shot["facts"]
        claim_ids = facts.get("claim_ids", [])
        if not claim_ids or not set(claim_ids) <= editorial.claims.keys():
            raise ValueError(f"Shot {shot['shot_id']} has unbound claims")
        supported = set().union(*(editorial.claims[key] for key in claim_ids))
        if set(facts["evidence_ids"]) != supported:
            raise ValueError(
                f"Shot {shot['shot_id']} evidence does not support its claims"
            )
    return {
        "project": file_identity(project_path),
        "frozen_audio": file_identity(audio),
        "freeze_receipt": file_identity(frozen_receipt_path),
        "cues": file_identity(root / voice["cues"]),
        "visual": file_identity(path),
        **({"visual_review": visual_review} if visual_review is not None else {}),
        "master_receipts": [
            file_identity(path.parent / shot["receipt"]) for shot in manifest["shots"]
        ],
        "frame_count": round(duration * fps),
        "cue_count": len(cues),
        **({"idc_editorial": inline_editorial} if inline_editorial is not None else {}),
    }


def require_registered_composition(episode_path, outputs):
    """Bind newly recorded compositions to the active entry's delivery receipt."""
    if not (ASSETS / ACTIVE_NAME).is_file():
        return
    baseline = resolve_baseline()
    editorial = read_editorial(episode_path)
    videos = [
        identity for identity in outputs if Path(identity["path"]).suffix == ".mp4"
    ]
    if len(videos) != 1:
        raise ValueError("A production composition must register exactly one MP4")
    video = videos[0]
    receipt_path = Path(video["path"]).with_name("production-receipt.json")
    receipt = read_json(receipt_path)
    if (
        receipt.get("kind") != "production_delivery"
        or receipt.get("mode") != "new"
        or receipt.get("baseline") != baseline.identity()
        or receipt.get("artifacts", {}).get("video.mp4") != video
    ):
        raise ValueError("Composition must come from the active production entry")
    for key in ("plan", "packages", "evidence_ids"):
        if receipt.get(key) != editorial.binding()[key]:
            raise ValueError(f"Composition {key} differs from the registered episode")
    episode = receipt["episode"]
    if (
        episode["episode_id"] != editorial.episode["episode_id"]
        or Path(episode["path"]).resolve() != episode_path.resolve()
        or receipt.get("draft") != editorial.episode["draft"]
    ):
        raise ValueError("Composition was produced for a different episode or draft")
    verify_identity(receipt["artifacts"]["validation.json"])
    validation = read_json(receipt["artifacts"]["validation.json"]["path"])
    if (
        validation.get("production_baseline") != baseline.identity()
        or validation.get("full_decode_passed") is not True
        or validation.get("artifacts", {}).get("video.mp4") != video
    ):
        raise ValueError("Composed media does not match the production render receipt")

    has_idc = any(package["domain"] == "idc" for package in editorial.packages)
    if baseline.document.get("idc_bookends") and has_idc:
        bookends = validation.get("idc_bookends", {})
        if (
            bookends.get("inputs") != receipt.get("idc_bookends")
            or bookends.get("video") != video
            or bookends.get("full_decode_passed") is not True
        ):
            raise ValueError("IDC composition needs a verified formal bookend delivery")


    if baseline.document.get("idc_editorial") == IDC_INLINE and has_idc:
        timing = receipt.get("inputs", {}).get("idc_editorial")
        if (
            not isinstance(timing, dict)
            or timing.get("mode") != IDC_INLINE
            or timing != validation.get("idc_editorial")
            or "idc_bookends" in validation
        ):
            raise ValueError("IDC composition needs a verified inline editorial delivery")
