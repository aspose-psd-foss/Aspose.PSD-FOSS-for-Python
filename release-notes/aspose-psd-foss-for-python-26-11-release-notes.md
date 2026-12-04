---
id: "aspose-psd-foss-for-python-26-11-release-notes"
slug: "aspose-psd-foss-for-python-26-11-release-notes"
linktitle: "Aspose.PSD FOSS for Python 26.11 - Release Notes"
title: "Aspose.PSD FOSS for Python 26.11 - Release Notes"
description: "Aspose.PSD FOSS for Python 26.11 - Release Notes – the latest updates and examples."
---

{{% alert color="primary" %}}
This page contains release notes for [Aspose.PSD FOSS for Python 26.11](https://pypi.org/project/aspose-psd-foss/)
{{% /alert %}}

# Release Aspose.PSD FOSS for Python 26.11

| **Key**       | **Summary**                                                                               | **Category** |
|:--------------|:------------------------------------------------------------------------------------------|:-------------|
| PSDFOSS-2     | Report errors for corrupted PSD image resources in Aspose.PSD FOSS                        | Feature |

This product provides functionality for PSD/PSB file processing. It is a simple library that helps you get started working with PSD and PSB files quickly. The first version focuses primarily on metadata exploration.

Please note that Aspose also offers the enterprise-quality Aspose.PSD, which additionally supports the AI file format, the ability to modify layers, masks, groups, effects, smart objects, and much more, as well as rendering of changes. So if the functionality of the FOSS version is not sufficient for your needs, visit https://releases.aspose.com/psd/ (available for .NET, Java and Python).

## **Public API Changes**

# **Added APIs:**
- None

# **Removed APIs:**
- None

## **Usage examples:**

**PSDFOSS-2. Report errors for corrupted PSD image resources in Aspose.PSD FOSS**

{{< highlight python >}}
import io
from aspose_psd_foss.coreexceptions import PsdLoadException
from aspose_psd_foss.resources.unknownresource import UnknownResource
from aspose_psd_foss.image import Image
from aspose_psd_foss.psdimage import PsdImage

def assert_malformed_block(bytes_data: bytes, section_end: int, block_offset: int, reason: str):
    """Utility to verify that loading a malformed resource raises the expected exception."""
    stream = io.BytesIO(bytes_data)
    stream.seek(block_offset)
    try:
        # Attempt to load the unknown resource, which should raise PsdLoadException
        UnknownResource.load(stream, section_end)
    except PsdLoadException as e:
        assert f"offset {block_offset}" in str(e), f"Missing offset info in exception: {e}"
        assert reason in str(e), f"Missing reason '{reason}' in exception: {e}"
    else:
        raise AssertionError("Expected PsdLoadException was not raised")

def build_resources_payload(resources):
    """Construct a binary payload for a list of (resource_id, name, data) tuples.
    This mirrors the structure used by the PSD spec for image resources.
    """
    from struct import pack
    payload = bytearray()
    for resource_id, name, data in resources:
        payload.extend(b"8BIM")
        payload.extend(pack(">h", resource_id))
        name_bytes = name.encode("ascii")
        payload.append(len(name_bytes))
        payload.extend(name_bytes)
        if (len(name_bytes) + 1) % 2 != 0:
            payload.append(0)
        payload.extend(pack(">I", len(data)))
        payload.extend(data)
        if len(data) % 2 == 1:
            payload.append(0)
    return bytes(payload)

# Example usage demonstrating the malformed block checks
if __name__ == "__main__":
    # Create a minimal resources block with a known resource ID (e.g., GlobalAngle = 0x03E9)
    block = build_resources_payload([(0x03E9, "glba", b"\x01")])
    # The following calls should raise errors due to malformed length fields
    assert_malformed_block(block, 12, 0, "payload length")
    assert_malformed_block(block, 16, 0, "payload")
{{< /highlight >}}
