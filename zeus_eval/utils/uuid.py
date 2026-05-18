# NEW FILE: Put this in /Users/friday/Desktop/Delta XYZ/bkup/Agent-Zeus/eval-engine/zeus_eval/utils/uuid.py
import uuid

# do not change this, or this will break backwards compatibility with existing UUIDs
ZEUS_UUID_NAMESPACE = uuid.uuid5(uuid.NAMESPACE_DNS, "zeus.tech")


def string_to_uuid(s: str) -> uuid.UUID:
    """Return a deterministic UUIDv5 for the input string."""
    return uuid.uuid5(ZEUS_UUID_NAMESPACE, s)
