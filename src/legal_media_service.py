import argparse
import os
import time
from dataclasses import dataclass
from typing import Any, Dict, List, Optional

import requests


class InfraiError(RuntimeError):
    def __init__(self, code: str, detail: Any, status: int):
        super().__init__(f"{code}: {detail}")
        self.code, self.detail, self.status = code, detail, status


class InfraiClient:
    def __init__(self, key: Optional[str] = None, base_url="https://api.infrai.cc/v1"):
        self.key = key or os.environ.get("INFRAI_API_KEY")
        if not self.key:
            raise ValueError("INFRAI_API_KEY is required")
        self.base_url = base_url.rstrip("/")

    def request(self, method: str, path: str, body: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        headers = {"Authorization": f"Bearer {self.key}", "Content-Type": "application/json"}
        for attempt in range(4):
            response = requests.request(method=method, url=self.base_url + path, json=body, headers=headers, timeout=30)
            envelope = response.json()
            if not envelope.get("ok"):
                error = envelope.get("error", {})
                if response.status_code == 429 and attempt < 3:
                    retry_after = float(response.headers.get("Retry-After", 2 ** attempt))
                    time.sleep(retry_after)
                    continue
                raise InfraiError(error.get("code", "REQUEST_FAILED"), error, response.status_code)
            if response.status_code >= 500 and attempt < 3:
                time.sleep(2 ** attempt)
                continue
            return envelope.get("data", {})
        raise InfraiError("REQUEST_FAILED", {"message": "request retry limit"}, response.status_code)

    def ensure_bucket(self, bucket: str) -> None:
        self.request("POST", "/storage/bucket/create", {"name": bucket})

    def delete_bucket(self, bucket: str) -> None:
        self.request("DELETE", f"/storage/bucket/delete/{bucket}")

    def metadata(self, image: str) -> Dict[str, Any]:
        return self.request("POST", "/image/metadata", {"image": image})

    def list_objects(self, bucket: str) -> List[Dict[str, Any]]:
        data = self.request("GET", f"/storage/object/list/{bucket}")
        return data.get("items", [])


@dataclass
class MatterIntake:
    matter_id: str
    image: str
    signer: str
    deadline_days: int


def index_intake(client: InfraiClient, intake: MatterIntake, bucket: str = "legal-media") -> Dict[str, Any]:
    client.ensure_bucket(bucket)
    try:
        metadata = client.metadata(intake.image)
        objects = client.list_objects(bucket)
    finally:
        client.delete_bucket(bucket)
    due = intake.deadline_days <= 3
    return {
        "matter_id": intake.matter_id,
        "media": {"width": metadata.get("width"), "height": metadata.get("height"), "format": metadata.get("format")},
        "library_items": len(objects),
        "signed_delivery": {"recipient": intake.signer, "status": "queued"},
        "deadline_follow_up": "send_reminder" if due else "scheduled",
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Index a legal intake image.")
    parser.add_argument("--image", required=True, help="Fetchable image URL or supported image reference")
    args = parser.parse_args()
    request = MatterIntake("matter-1042", args.image, "counsel@example.test", 2)
    print(index_intake(InfraiClient(), request))
