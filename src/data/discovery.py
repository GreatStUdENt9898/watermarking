"""
Automatic dataset discovery and image-mask pairing module.
Supports CASIA v2.0, CoMoFoD, MIML, and generic folder structures.
"""
from pathlib import Path
from typing import Dict, List, Optional, Tuple
import re

from src.utils.logger import get_logger

logger = get_logger("dataset_discovery")

SUPPORTED_IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".tif", ".tiff", ".bmp"}


class DatasetSample:
    """Represents a discovered raw dataset sample prior to deep validation."""

    def __init__(
        self,
        sample_id: str,
        image_path: Path,
        mask_path: Optional[Path],
        class_label: str,  # 'authentic' or 'tampered'
        manipulation_type: str,  # 'authentic', 'splicing', 'copy-move', 'inpainting', 'unknown'
        dataset_source: str,  # 'casia2', 'comofod', 'miml', 'generic'
        source_group_id: str,  # Used to avoid train/test leakage
        is_trusted_authentic: bool = False,
    ):
        self.sample_id = sample_id
        self.image_path = Path(image_path)
        self.mask_path = Path(mask_path) if mask_path else None
        self.class_label = class_label
        self.manipulation_type = manipulation_type
        self.dataset_source = dataset_source
        self.source_group_id = source_group_id
        self.is_trusted_authentic = is_trusted_authentic

    def to_dict(self) -> Dict:
        return {
            "sample_id": self.sample_id,
            "image_path": str(self.image_path),
            "mask_path": str(self.mask_path) if self.mask_path else "",
            "class_label": self.class_label,
            "manipulation_type": self.manipulation_type,
            "dataset_source": self.dataset_source,
            "source_group_id": self.source_group_id,
            "is_trusted_authentic": self.is_trusted_authentic,
        }


class DatasetDiscoverer:
    """Discovers, parses, and pairs forensic datasets across directories."""

    def __init__(self, root_dir: Path):
        self.root_dir = Path(root_dir)

    def discover_all(self) -> List[DatasetSample]:
        """Discovers all recognizable datasets under root_dir."""
        if not self.root_dir.exists():
            logger.warning(f"Root dataset directory does not exist: {self.root_dir}")
            return []

        samples: List[DatasetSample] = []

        # Check for specific known layouts or generic layouts
        # 1. CoMoFoD check
        comofod_samples = self.discover_comofod()
        if comofod_samples:
            logger.info(f"Discovered {len(comofod_samples)} CoMoFoD samples.")
            samples.extend(comofod_samples)

        # 2. CASIA v2.0 check
        casia_samples = self.discover_casia2()
        if casia_samples:
            logger.info(f"Discovered {len(casia_samples)} CASIA v2.0 samples.")
            samples.extend(casia_samples)

        # 3. MIML / Generic image-mask pairs check
        generic_samples = self.discover_generic_paired()
        if generic_samples:
            # Exclude already discovered paths
            known_paths = {s.image_path.resolve() for s in samples}
            filtered_generic = [
                s for s in generic_samples if s.image_path.resolve() not in known_paths
            ]
            if filtered_generic:
                logger.info(f"Discovered {len(filtered_generic)} generic/MIML paired samples.")
                samples.extend(filtered_generic)

        logger.info(f"Total discovered samples across all sources: {len(samples)}")
        return samples

    def discover_comofod(self) -> List[DatasetSample]:
        """Discovers CoMoFoD dataset following strict _O, _F, _B conventions."""
        samples: List[DatasetSample] = []
        # Look for potential comofod folders or files matching pattern: \d+_[OFBM]
        image_files = [
            p
            for p in self.root_dir.rglob("*")
            if p.suffix.lower() in SUPPORTED_IMAGE_EXTENSIONS
        ]

        # Group by directory and base ID
        pattern = re.compile(r"^(\d+)_([OFBMS]+)(.*)$", re.IGNORECASE)

        # Map base_id -> dict of files: 'O', 'B', 'F_variants'
        dirs_with_comofod = {}
        for p in image_files:
            m = pattern.match(p.stem)
            if m:
                parent = p.parent
                if parent not in dirs_with_comofod:
                    dirs_with_comofod[parent] = {}
                base_id = m.group(1)
                file_type = m.group(2).upper()
                variant = m.group(3)
                if base_id not in dirs_with_comofod[parent]:
                    dirs_with_comofod[parent][base_id] = {
                        "O": None,
                        "B": None,
                        "F": [],
                    }

                if file_type == "O":
                    dirs_with_comofod[parent][base_id]["O"] = p
                elif file_type == "B":
                    dirs_with_comofod[parent][base_id]["B"] = p
                elif file_type.startswith("F"):
                    dirs_with_comofod[parent][base_id]["F"].append(p)

        for parent_dir, id_map in dirs_with_comofod.items():
            for base_id, entries in id_map.items():
                binary_mask = entries["B"]

                # Authentic sample (O)
                if entries["O"]:
                    samples.append(
                        DatasetSample(
                            sample_id=f"comofod_{base_id}_O",
                            image_path=entries["O"],
                            mask_path=None,  # Verified authentic
                            class_label="authentic",
                            manipulation_type="authentic",
                            dataset_source="comofod",
                            source_group_id=f"comofod_{base_id}",
                            is_trusted_authentic=True,
                        )
                    )

                # Forged variations (F, F_BC1, etc.)
                for forged_path in entries["F"]:
                    samples.append(
                        DatasetSample(
                            sample_id=f"comofod_{forged_path.stem}",
                            image_path=forged_path,
                            mask_path=binary_mask,  # Mapped to base binary mask
                            class_label="tampered",
                            manipulation_type="copy-move",
                            dataset_source="comofod",
                            source_group_id=f"comofod_{base_id}",
                            is_trusted_authentic=False,
                        )
                    )

        return samples

    def discover_casia2(self) -> List[DatasetSample]:
        """Discovers CASIA v2.0 dataset (Au/ and Tp/ directories with groundtruth lookup)."""
        samples: List[DatasetSample] = []

        # Find Au folders
        au_folders = [
            p
            for p in self.root_dir.rglob("*")
            if p.is_dir() and p.name.lower() in {"au", "authentic"}
        ]
        # Find Tp folders
        tp_folders = [
            p
            for p in self.root_dir.rglob("*")
            if p.is_dir() and p.name.lower() in {"tp", "tampered"}
        ]

        # Look for potential ground truth mask folders
        gt_folders = [
            p
            for p in self.root_dir.rglob("*")
            if p.is_dir()
            and any(
                k in p.name.lower()
                for k in ["groundtruth", "casia 2 groundtruth", "masks", "gt"]
            )
        ]

        # Map ground truth mask filenames
        gt_mask_lookup: Dict[str, Path] = {}
        for gt_dir in gt_folders:
            for mask_file in gt_dir.rglob("*"):
                if mask_file.suffix.lower() in SUPPORTED_IMAGE_EXTENSIONS:
                    # Clean stem by removing '_gt', '_mask', etc.
                    clean_stem = mask_file.stem.lower()
                    clean_stem = re.sub(r"(_gt|_mask|_b)$", "", clean_stem)
                    gt_mask_lookup[clean_stem] = mask_file
                    gt_mask_lookup[mask_file.stem.lower()] = mask_file

        # Process Authentic images
        for au_dir in au_folders:
            for img_file in au_dir.iterdir():
                if img_file.suffix.lower() in SUPPORTED_IMAGE_EXTENSIONS:
                    stem = img_file.stem
                    # Extract source ID (e.g. 'Au_nat_00001' -> 'nat_00001')
                    parts = stem.split("_")
                    group_id = "_".join(parts[1:]) if len(parts) > 1 else stem
                    samples.append(
                        DatasetSample(
                            sample_id=f"casia2_{stem}",
                            image_path=img_file,
                            mask_path=None,
                            class_label="authentic",
                            manipulation_type="authentic",
                            dataset_source="casia2",
                            source_group_id=f"casia2_{group_id}",
                            is_trusted_authentic=True,
                        )
                    )

        # Process Tampered images
        for tp_dir in tp_folders:
            for img_file in tp_dir.iterdir():
                if img_file.suffix.lower() in SUPPORTED_IMAGE_EXTENSIONS:
                    stem = img_file.stem
                    # Identify manipulation type from naming convention
                    # Tp_S = Splicing, Tp_D = Copy-Move (CASIA standard)
                    man_type = "unknown"
                    if stem.startswith("Tp_S") or "_S_" in stem:
                        man_type = "splicing"
                    elif stem.startswith("Tp_D") or "_D_" in stem:
                        man_type = "copy-move"

                    # Grouping rule: extract constituent image codes to avoid source leakage
                    # Example: Tp_S_CRN_M_N_nat00001_nat00002_00001 -> 'nat00001_nat00002'
                    source_match = re.search(
                        r"([a-z]{3}\d{4,5})_([a-z]{3}\d{4,5})", stem, re.IGNORECASE
                    )
                    if source_match:
                        group_id = f"{source_match.group(1)}_{source_match.group(2)}"
                    else:
                        group_id = stem

                    # Lookup groundtruth mask
                    matched_mask = (
                        gt_mask_lookup.get(stem.lower())
                        or gt_mask_lookup.get(re.sub(r"(_gt|_mask)$", "", stem.lower()))
                    )

                    samples.append(
                        DatasetSample(
                            sample_id=f"casia2_{stem}",
                            image_path=img_file,
                            mask_path=matched_mask,
                            class_label="tampered",
                            manipulation_type=man_type,
                            dataset_source="casia2",
                            source_group_id=f"casia2_{group_id}",
                            is_trusted_authentic=False,
                        )
                    )

        return samples

    def discover_generic_paired(self) -> List[DatasetSample]:
        """Discovers generic or MIML-style datasets (e.g. imgs/ and masks/ paired by stem)."""
        samples: List[DatasetSample] = []

        # Find folders named images/imgs and paired with masks/
        imgs_dirs = [
            p
            for p in self.root_dir.rglob("*")
            if p.is_dir() and p.name.lower() in {"images", "imgs", "image", "forged"}
        ]

        for img_dir in imgs_dirs:
            parent = img_dir.parent
            # Look for neighbor masks folder
            mask_dir_candidates = [
                d
                for d in parent.iterdir()
                if d.is_dir() and d.name.lower() in {"masks", "mask", "gt", "groundtruth"}
            ]
            if not mask_dir_candidates:
                continue

            mask_dir = mask_dir_candidates[0]
            # Map mask stems
            mask_map = {
                m.stem.lower(): m
                for m in mask_dir.iterdir()
                if m.suffix.lower() in SUPPORTED_IMAGE_EXTENSIONS
            }

            for img_file in img_dir.iterdir():
                if img_file.suffix.lower() in SUPPORTED_IMAGE_EXTENSIONS:
                    stem = img_file.stem
                    lower_stem = stem.lower()
                    matched_mask = mask_map.get(lower_stem) or mask_map.get(
                        f"{lower_stem}_mask"
                    )

                    # Determine source dataset name from parent path
                    ds_name = "generic"
                    if "miml" in str(parent).lower():
                        ds_name = "miml"
                    elif "synthetic" in str(parent).lower() or "smoke" in str(parent).lower():
                        ds_name = "synthetic"

                    # Check if sample is explicitly authentic
                    is_auth = (
                        lower_stem.startswith(("auth_", "authentic_", "au_", "orig_"))
                        or "authentic" in str(img_dir).lower()
                        or "pristine" in str(img_dir).lower()
                    )

                    if is_auth:
                        class_label = "authentic"
                        manip_type = "authentic"
                        trusted_auth = True
                        matched_mask = None
                    else:
                        class_label = "tampered"
                        trusted_auth = False
                        if lower_stem.startswith(("cm_", "copymove_", "cmfd_")):
                            manip_type = "copy-move"
                        elif lower_stem.startswith(("splice_", "splicing_")):
                            manip_type = "splicing"
                        else:
                            manip_type = "splicing"

                    samples.append(
                        DatasetSample(
                            sample_id=f"{ds_name}_{stem}",
                            image_path=img_file,
                            mask_path=matched_mask,
                            class_label=class_label,
                            manipulation_type=manip_type,
                            dataset_source=ds_name,
                            source_group_id=f"{ds_name}_{stem}",
                            is_trusted_authentic=trusted_auth,
                        )
                    )

        return samples
