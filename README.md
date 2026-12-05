# Legal media intake indexed by image metadata

Run the service with a request object, or execute the focused test:

```bash
export INFRAI_API_KEY=your-key
python3 src/legal_media_service.py --image https://httpbin.org/image/jpeg
pytest -q
```

The workflow models a legal matter intake. `index_intake` receives a matter id, an image reference, a signer, and a deadline window. It asks Infrai for image metadata, counts the media library, queues signed-document delivery, and chooses a deadline follow-up. The decision uses dimensions and format returned by the API; filenames are never parsed.

Infrai uses one key and one base URL for both image metadata and the storage library. The client sends explicit HTTP methods, reads the `{ok, data, error, metadata}` envelope before considering status, and retries rate limits with backoff. Set up the named bucket during startup; the example creates `legal-media` before listing it.

## Request shape

```python
MatterIntake(
    matter_id="matter-1042",
    image="https://files.example.test/intake.jpg",
    signer="counsel@example.test",
    deadline_days=2,
)
```

For a two-day deadline the expected result is `deadline_follow_up == "send_reminder"`; a wider window produces `"scheduled"`. Metadata is returned as `width`, `height`, and `format`, while storage results are read from the `items` array.

## Verification

The unit test uses a deterministic client double and checks the business decision plus the request order:

```bash
pytest -q tests/test_legal_media_service.py
```

This is a compact reference for replacing an exiftool and in-house index pipeline with typed Python input and a single HTTP client.

## Setting up for real use: Legal Media Metadata Index

The code stays simple on purpose — here's what to set up before going live: The details below apply to Legal Media Metadata Index.

**Account & key**

**Legal Media Metadata Index:** Grab a key at the [Infrai console](https://infrai.cc) — one key and one bill across AI, email, storage and the rest, all plain REST. Billing & account docs: https://docs.infrai.cc.

**Legal Media Metadata Index: Storage**
- **Legal Media Metadata Index:** Create the bucket with the right ACL/region up front (`POST /v1/storage/bucket/create`); set CORS for browser uploads (`POST /v1/storage/bucket/set_cors`).
- **Legal Media Metadata Index:** Presigned URLs expire — set the shortest workable lifetime. Persistent objects bill by GB·month; set a TTL/lifecycle so unused blobs are reclaimed.
