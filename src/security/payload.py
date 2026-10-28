"""
Cryptographic Authentication Payload Module.
Defines versioned, canonical authentication payloads containing image identifiers,
integrity commitments (SHA-256), timestamps, signatures, and verification metadata.
Supports canonical JSON serialization, compact binary wire formats, and CRC32 error detection.
"""
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
import hashlib
import json
import struct
from typing import Any, Dict, Optional, Tuple
import uuid
import zlib


MAGIC_HEADER = b"SAIF"  # Self-Authenticating Image Forensics
MODE_JSON = 1
MODE_COMPACT = 2
MODE_LOCATOR = 3  # Compact 64-byte payload (512 bits) for 128x128 images with external manifest


@dataclass
class AuthenticationPayload:
    """Versioned authentication metadata payload for digital image provenance and integrity."""

    image_id: str = ""                 # Unique UUID or content-derived identifier
    integrity_hash: str = ""           # SHA-256 hex digest of authenticated master image (H_orig)
    container_hash: str = ""           # SHA-256 hex digest of watermarked distribution container (H_container)
    manifest_hash: str = ""            # SHA-256 hex digest of authenticated manifest (for MODE_LOCATOR)
    creator_id: str = "anonymous"       # Creator, camera, or organization identifier
    timestamp: str = ""                # ISO 8601 UTC creation timestamp
    sig_alg: str = "ed25519"           # Signature algorithm (default: Ed25519)
    public_key_id: str = ""            # Key fingerprint (first 16 hex chars of SHA-256 of public key)
    signature: Optional[str] = None    # Hex-encoded digital signature
    version: int = MODE_COMPACT        # Default to high-efficiency compact wire mode
    image_width: int = 0               # Image width in pixels
    image_height: int = 0              # Image height in pixels

    def __post_init__(self):
        if not self.timestamp:
            self.timestamp = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        if not self.image_id:
            self.image_id = str(uuid.uuid4())

    def canonical_dict(self) -> Dict[str, Any]:
        """Returns ordered dictionary of signed fields (strictly excluding signature)."""
        d = {
            "version": self.version,
            "image_id": self.image_id,
            "creator_id": self.creator_id,
            "timestamp": self.timestamp,
            "integrity_hash": self.integrity_hash.lower(),
            "sig_alg": self.sig_alg.lower(),
            "public_key_id": self.public_key_id.lower(),
        }
        if self.container_hash:
            d["container_hash"] = self.container_hash.lower()
        if self.image_width > 0 and self.image_height > 0:
            d["image_dimensions"] = f"{self.image_width}x{self.image_height}"
        return d

    def get_creator_hash(self) -> int:
        """Extracts deterministic uint32 hash for creator_id."""
        if self.creator_id.startswith("creator_") and len(self.creator_id) == 16:
            try:
                return int(self.creator_id[8:], 16)
            except ValueError:
                pass
        return zlib.crc32(self.creator_id.encode("utf-8")) & 0xFFFFFFFF

    def canonical_bytes(self) -> bytes:
        """Returns deterministic, canonical bytes for signature generation and verification.
        - For MODE_COMPACT: fixed binary sequence of committed fields.
        - For MODE_JSON: RFC 8785 compliant sorted JSON without whitespace.
        """
        if self.version == MODE_COMPACT:
            try:
                raw_uuid = uuid.UUID(self.image_id).bytes
            except Exception:
                raw_uuid = hashlib.md5(self.image_id.encode("utf-8")).digest()

            raw_hash = bytes.fromhex(self.integrity_hash.lower())
            try:
                dt = datetime.fromisoformat(self.timestamp.replace("Z", "+00:00"))
                epoch_ts = int(dt.timestamp())
            except Exception:
                epoch_ts = int(datetime.now(timezone.utc).timestamp())

            creator_h = self.get_creator_hash()

            pub_bytes = (
                bytes.fromhex(self.public_key_id[:16])
                if len(self.public_key_id) >= 16
                else b"\x00" * 8
            )

            return struct.pack(
                ">B16s32sII8s",
                MODE_COMPACT,
                raw_uuid,
                raw_hash,
                epoch_ts,
                creator_h,
                pub_bytes,
            )
        elif self.version == MODE_LOCATOR:
            try:
                raw_uuid = uuid.UUID(self.image_id).bytes
            except Exception:
                raw_uuid = hashlib.md5(self.image_id.encode("utf-8")).digest()

            hash_hex = self.manifest_hash if self.manifest_hash else self.integrity_hash
            raw_hash = bytes.fromhex(hash_hex.lower()[:64].ljust(64, "0"))
            try:
                dt = datetime.fromisoformat(self.timestamp.replace("Z", "+00:00"))
                epoch_ts = int(dt.timestamp())
            except Exception:
                epoch_ts = int(datetime.now(timezone.utc).timestamp())

            creator_h = self.get_creator_hash() & 0xFFFF
            flags = 0

            return struct.pack(
                ">B16s32sIHb",
                MODE_LOCATOR,
                raw_uuid,
                raw_hash,
                epoch_ts,
                creator_h,
                flags,
            )
        else:
            cdict = self.canonical_dict()
            return json.dumps(cdict, sort_keys=True, separators=(",", ":")).encode("utf-8")


    def to_dict(self) -> Dict[str, Any]:
        """Converts entire payload including signature to dictionary."""
        d = self.canonical_dict()
        d["signature"] = self.signature or ""
        return d

    def to_json(self) -> str:
        """Converts payload to formatted JSON string."""
        return json.dumps(self.to_dict(), indent=2)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "AuthenticationPayload":
        """Reconstructs payload from dictionary with validation."""
        required = ["image_id", "integrity_hash"]
        for r in required:
            if r not in data:
                raise ValueError(f"Missing required payload field: {r}")

        return cls(
            version=int(data.get("version", MODE_COMPACT)),
            image_id=str(data["image_id"]),
            integrity_hash=str(data["integrity_hash"]),
            creator_id=str(data.get("creator_id", "anonymous")),
            timestamp=str(data.get("timestamp", "")),
            sig_alg=str(data.get("sig_alg", "ed25519")),
            public_key_id=str(data.get("public_key_id", "")),
            signature=data.get("signature") if data.get("signature") else None,
        )

    @classmethod
    def from_json(cls, json_str: str) -> "AuthenticationPayload":
        """Parses payload from JSON string."""
        data = json.loads(json_str)
        return cls.from_dict(data)

    def to_binary(self, compact: Optional[bool] = None) -> bytes:
        """Serializes payload into binary packet with length framing and CRC32.

        Supports two wire formats:
        - MODE_COMPACT (ver=2, default): 137 bytes total. Raw 16-byte UUID, 32-byte hash,
          uint32 timestamp, uint32 creator hash, 8-byte pubkey ID, 64-byte signature + CRC32.
        - MODE_JSON (ver=1): Standard canonical JSON + 64-byte signature + CRC32.
        """
        use_compact = compact if compact is not None else (self.version == MODE_COMPACT)

        if self.version == MODE_LOCATOR:
            # 64-byte authenticated provenance locator (512 bits)
            try:
                raw_uuid = uuid.UUID(self.image_id).bytes
            except Exception:
                raw_uuid = hashlib.md5(self.image_id.encode("utf-8")).digest()

            hash_hex = self.manifest_hash if self.manifest_hash else self.integrity_hash
            raw_hash = bytes.fromhex(hash_hex.lower()[:64].ljust(64, "0"))
            try:
                dt = datetime.fromisoformat(self.timestamp.replace("Z", "+00:00"))
                epoch_ts = int(dt.timestamp())
            except Exception:
                epoch_ts = int(datetime.now(timezone.utc).timestamp())

            creator_h = self.get_creator_hash() & 0xFFFF
            flags = 0

            body = struct.pack(
                ">4sB16s32sIHb",
                MAGIC_HEADER,
                MODE_LOCATOR,
                raw_uuid,
                raw_hash,
                epoch_ts,
                creator_h,
                flags,
            )
            crc = zlib.crc32(body) & 0xFFFFFFFF
            return body + struct.pack(">I", crc)  # Exactly 64 bytes (512 bits)
        elif use_compact:
            # 1. Parse Image UUID to 16 bytes
            try:
                raw_uuid = uuid.UUID(self.image_id).bytes
            except Exception:
                raw_uuid = hashlib.md5(self.image_id.encode("utf-8")).digest()

            # 2. Raw SHA-256 integrity hash (32 bytes)
            raw_hash = bytes.fromhex(self.integrity_hash.lower())

            # 3. Unix epoch timestamp (uint32)
            try:
                dt = datetime.fromisoformat(self.timestamp.replace("Z", "+00:00"))
                epoch_ts = int(dt.timestamp())
            except Exception:
                epoch_ts = int(datetime.now(timezone.utc).timestamp())

            # 4. Creator ID hash (uint32)
            creator_h = self.get_creator_hash()

            # 5. Public key ID (8 bytes)
            pub_bytes = (
                bytes.fromhex(self.public_key_id[:16])
                if len(self.public_key_id) >= 16
                else b"\x00" * 8
            )

            # 6. Signature (64 bytes)
            sig_bytes = bytes.fromhex(self.signature) if self.signature else (b"\x00" * 64)

            # Assemble compact body: Magic (4) + Ver (1) + UUID (16) + Hash (32) + Time (4) + Creator (4) + PubID (8) + Sig (64) = 133 bytes
            body = struct.pack(
                ">4sB16s32sII8s64s",
                MAGIC_HEADER,
                MODE_COMPACT,
                raw_uuid,
                raw_hash,
                epoch_ts,
                creator_h,
                pub_bytes,
                sig_bytes,
            )
            crc = zlib.crc32(body) & 0xFFFFFFFF
            return body + struct.pack(">I", crc)  # 137 bytes total
        else:
            # Standard JSON framing
            canon_bytes = self.canonical_bytes()
            sig_bytes = bytes.fromhex(self.signature) if self.signature else b""

            header = struct.pack(">4sBH", MAGIC_HEADER, MODE_JSON, len(canon_bytes))
            sig_header = struct.pack(">H", len(sig_bytes))

            packet_body = header + canon_bytes + sig_header + sig_bytes
            crc = zlib.crc32(packet_body) & 0xFFFFFFFF
            return packet_body + struct.pack(">I", crc)

    @classmethod
    def from_binary(cls, data: bytes) -> "AuthenticationPayload":
        """Deserializes payload from binary packet with CRC32 integrity verification."""
        if len(data) < 13:
            raise ValueError(f"Packet too short: {len(data)} bytes.")

        magic, version = struct.unpack(">4sB", data[:5])
        if magic != MAGIC_HEADER:
            raise ValueError(f"Invalid magic header: {magic} (expected {MAGIC_HEADER})")

        if version == MODE_LOCATOR:
            if len(data) < 64:
                raise ValueError(f"Locator packet truncated: requires 64 bytes, got {len(data)}.")

            packet_bytes = data[:64]
            expected_crc = struct.unpack(">I", packet_bytes[-4:])[0]
            actual_crc = zlib.crc32(packet_bytes[:-4]) & 0xFFFFFFFF
            if expected_crc != actual_crc:
                raise ValueError(
                    f"Payload CRC32 checksum mismatch: expected {expected_crc:08X}, got {actual_crc:08X}."
                )

            _, _, raw_uuid, raw_hash, epoch_ts, creator_h, flags = struct.unpack(
                ">4sB16s32sIHb", packet_bytes[:-4]
            )

            img_id = str(uuid.UUID(bytes=raw_uuid))
            integ_hash = raw_hash.hex().lower()
            ts = datetime.fromtimestamp(epoch_ts, tz=timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

            return cls(
                version=MODE_LOCATOR,
                image_id=img_id,
                integrity_hash=integ_hash,
                manifest_hash=integ_hash,
                creator_id=f"creator_{creator_h:04x}",
                timestamp=ts,
                sig_alg="ed25519",
            )

        elif version == MODE_COMPACT:
            # Compact packet: exactly 137 bytes
            if len(data) < 137:
                raise ValueError(f"Compact packet truncated: requires 137 bytes, got {len(data)}.")

            packet_bytes = data[:137]
            expected_crc = struct.unpack(">I", packet_bytes[-4:])[0]
            actual_crc = zlib.crc32(packet_bytes[:-4]) & 0xFFFFFFFF
            if expected_crc != actual_crc:
                raise ValueError(
                    f"Payload CRC32 checksum mismatch: expected {expected_crc:08X}, got {actual_crc:08X}."
                )

            _, _, raw_uuid, raw_hash, epoch_ts, creator_h, pub_bytes, sig_bytes = struct.unpack(
                ">4sB16s32sII8s64s", packet_bytes[:-4]
            )

            img_id = str(uuid.UUID(bytes=raw_uuid))
            integ_hash = raw_hash.hex().lower()
            ts = datetime.fromtimestamp(epoch_ts, tz=timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
            sig_hex = sig_bytes.hex().lower()
            pub_hex = pub_bytes.hex().lower()

            return cls(
                version=MODE_COMPACT,
                image_id=img_id,
                integrity_hash=integ_hash,
                creator_id=f"creator_{creator_h:08x}",
                timestamp=ts,
                sig_alg="ed25519",
                public_key_id=pub_hex,
                signature=sig_hex,
            )

        elif version == MODE_JSON:
            canon_len = struct.unpack(">H", data[5:7])[0]
            sig_len_offset = 7 + canon_len
            if sig_len_offset + 2 > len(data):
                raise ValueError("Corrupted packet: buffer truncated before signature length.")

            sig_len = struct.unpack(">H", data[sig_len_offset : sig_len_offset + 2])[0]
            total_len = 7 + canon_len + 2 + sig_len + 4

            if total_len > len(data):
                raise ValueError(f"Packet truncated: requires {total_len} bytes, buffer has {len(data)} bytes.")

            packet_bytes = data[:total_len]
            expected_crc = struct.unpack(">I", packet_bytes[-4:])[0]
            actual_crc = zlib.crc32(packet_bytes[:-4]) & 0xFFFFFFFF
            if expected_crc != actual_crc:
                raise ValueError(
                    f"Payload CRC32 checksum mismatch: expected {expected_crc:08X}, got {actual_crc:08X}."
                )

            canon_bytes = packet_bytes[7 : 7 + canon_len]
            sig_bytes = packet_bytes[sig_len_offset + 2 : sig_len_offset + 2 + sig_len]
            sig_hex = sig_bytes.hex() if sig_len > 0 else None

            canon_dict = json.loads(canon_bytes.decode("utf-8"))
            canon_dict["signature"] = sig_hex
            return cls.from_dict(canon_dict)
        else:
            raise ValueError(f"Unsupported payload wire version: {version}")

    def to_bit_array(self) -> Tuple[bytes, int]:
        """Returns binary packet and total bit count."""
        pkt = self.to_binary()
        return pkt, len(pkt) * 8

    def export_manifest(self) -> Dict[str, Any]:
        """Exports the full authenticated manifest including all hashes, metadata, and signature."""
        return {
            "format_version": "1.0",
            "image_id": self.image_id,
            "creator_id": self.creator_id,
            "timestamp": self.timestamp,
            "image_dimensions": f"{self.image_width}x{self.image_height}" if self.image_width else None,
            "original_sha256": self.integrity_hash,
            "container_sha256": self.container_hash or None,
            "manifest_sha256": self.manifest_hash or hashlib.sha256(self.canonical_bytes()).hexdigest().lower(),
            "signature_algorithm": self.sig_alg,
            "public_key_fingerprint": self.public_key_id,
            "signature": self.signature or "",
        }

    def save_manifest(self, path: Any) -> Any:
        """Serializes and saves authenticated manifest JSON to disk."""
        from pathlib import Path
        p = Path(path)
        p.parent.mkdir(parents=True, exist_ok=True)
        with open(p, "w", encoding="utf-8") as f:
            json.dump(self.export_manifest(), f, indent=2)
        return p

    @classmethod
    def load_manifest(cls, path: Any) -> "AuthenticationPayload":
        """Loads and parses an authenticated manifest JSON file."""
        from pathlib import Path
        with open(Path(path), "r", encoding="utf-8") as f:
            data = json.load(f)
        dim = data.get("image_dimensions")
        w, h = (0, 0)
        if dim and "x" in dim:
            parts = dim.split("x")
            w, h = int(parts[0]), int(parts[1])
        return cls(
            version=MODE_COMPACT,
            image_id=data.get("image_id", ""),
            integrity_hash=data.get("original_sha256", ""),
            container_hash=data.get("container_sha256") or "",
            manifest_hash=data.get("manifest_sha256") or "",
            creator_id=data.get("creator_id", "anonymous"),
            timestamp=data.get("timestamp", ""),
            sig_alg=data.get("signature_algorithm", "ed25519"),
            public_key_id=data.get("public_key_fingerprint", ""),
            signature=data.get("signature") or None,
            image_width=w,
            image_height=h,
        )

