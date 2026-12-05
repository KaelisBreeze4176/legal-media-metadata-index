import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.legal_media_service import InfraiClient, MatterIntake, index_intake


class FakeClient(InfraiClient):
    def __init__(self):
        self.calls = []

    def ensure_bucket(self, bucket):
        self.calls.append(("bucket", bucket))

    def delete_bucket(self, bucket):
        self.calls.append(("delete", bucket))

    def metadata(self, image):
        self.calls.append(("metadata", image))
        return {"width": 1200, "height": 800, "format": "jpeg"}

    def list_objects(self, bucket):
        self.calls.append(("list", bucket))
        return [{"key": "signed/1042.pdf"}]


def test_intake_uses_metadata_and_reminds_near_deadline():
    client = FakeClient()
    result = index_intake(client, MatterIntake("1042", "img-1", "legal@example.test", 2), "case-media")
    assert result["media"] == {"width": 1200, "height": 800, "format": "jpeg"}
    assert result["library_items"] == 1
    assert result["deadline_follow_up"] == "send_reminder"
    assert client.calls == [("bucket", "case-media"), ("metadata", "img-1"), ("list", "case-media"), ("delete", "case-media")]


def test_intake_cleans_up_bucket_when_metadata_fails():
    client = FakeClient()

    def fail_metadata(image):
        raise RuntimeError("metadata failed")

    client.metadata = fail_metadata
    with pytest.raises(RuntimeError, match="metadata failed"):
        index_intake(client, MatterIntake("1042", "img-1", "legal@example.test", 2))
    assert client.calls == [("bucket", "legal-media"), ("delete", "legal-media")]
