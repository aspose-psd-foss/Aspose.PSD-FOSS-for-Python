---
id: "aspose-psd-foss-for-python-26-12-release-notes"
slug: "aspose-psd-foss-for-python-26-12-release-notes"
linktitle: "Aspose.PSD FOSS for Python 26.12 - Release Notes"
title: "Aspose.PSD FOSS for Python 26.12 - Release Notes"
description: "Aspose.PSD FOSS for Python 26.12 - Release Notes – the latest updates and examples."
---

{{% alert color="primary" %}}
This page contains release notes for [Aspose.PSD FOSS for Python 26.12](https://pypi.org/project/aspose-psd-foss/)
{{% /alert %}}

# Release Aspose.PSD FOSS for Python 26.12

| **Key**   | **Summary**                                                | **Category** |
|:----------|:-----------------------------------------------------------|:-------------|
| PSDFOSS-4 | Support of the export from PSD to PNG file                | Feature      |

Aspose.PSD FOSS for Python 26.12 adds the ability to export PSD/PSB documents to PNG files, either to a file path or to a stream, with optional area selection. The library continues to provide a lightweight, pure‑Python API for metadata inspection and non‑rendering edits.

> **Note** – For full‑featured editing, rendering, AI file support and additional blend‑mode operations see the commercial **Aspose.PSD** product (available for .NET, Java and Python).

## **Public API Changes**

# **Added APIs:**

M:Aspose.PSD.Image.Save(System.String,Aspose.PSD.ImageOptionsBase)
M:Aspose.PSD.Image.Save(System.String,Aspose.PSD.ImageOptionsBase,Aspose.PSD.Rectangle)
M:Aspose.PSD.Image.Save(System.IO.Stream,Aspose.PSD.ImageOptionsBase)
M:Aspose.PSD.Image.Save(System.IO.Stream,Aspose.PSD.ImageOptionsBase,Aspose.PSD.Rectangle)
T:Aspose.PSD.ImageOptionsBase
M:Aspose.PSD.ImageOptionsBase.#ctor
M:Aspose.PSD.ImageOptionsBase.Dispose
T:Aspose.PSD.ImageOptions.PngOptions
M:Aspose.PSD.ImageOptions.PngOptions.#ctor
T:Aspose.PSD.CoreExceptions.ImageException
M:Aspose.PSD.CoreExceptions.ImageException.#ctor(System.String)
M:Aspose.PSD.CoreExceptions.ImageException.#ctor(System.String,System.Exception)
T:Aspose.PSD.CoreExceptions.ImageSaveException
M:Aspose.PSD.CoreExceptions.ImageSaveException.#ctor(System.String)
M:Aspose.PSD.CoreExceptions.ImageSaveException.#ctor(System.String,System.Exception)

# **Removed APIs:**  
- None

## **Usage examples**

**PSDFOSS-4. Support of the export from PSD to PNG file**

{{< highlight python >}}
from aspose_psd_foss.image import Image
from aspose_psd_foss.psdimage import PsdImage
from aspose_psd_foss.imageoptions.pngoptions import PngOptions

# Load a PSD file
input_path = "input.psd"
output_path = "output.png"

with Image.load(input_path) as img:
    # Export the whole canvas to PNG
    img.save(output_path, PngOptions())

print(f"PSD exported to PNG: {output_path}")
{{< /highlight >}}

**Advanced export with area selection**

{{< highlight python >}}
from aspose_psd_foss.image import Image
from aspose_psd_foss.psdimage import PsdImage
from aspose_psd_foss.imageoptions.pngoptions import PngOptions
from aspose_psd_foss.rectangle import Rectangle

input_path = "input.psd"
output_path = "output-crop.png"

with Image.load(input_path) as img:
    # Export only a specific area of the image (x, y, width, height)
    area = Rectangle(10, 10, 100, 100)
    img.save(output_path, PngOptions(), area)

print(f"Cropped PSD exported to PNG: {output_path}")
{{< /highlight >}}

**Export to stream**

{{< highlight python >}}
import io
from aspose_psd_foss.image import Image
from aspose_psd_foss.psdimage import PsdImage
from aspose_psd_foss.imageoptions.pngoptions import PngOptions

input_path = "input.psd"

with Image.load(input_path) as img:
    # Export to an in‑memory stream
    output_stream = io.BytesIO()
    img.save(output_stream, PngOptions())
    png_bytes = output_stream.getvalue()

    # Write the PNG bytes to a file (optional)
    with open("output-stream.png", "wb") as f:
        f.write(png_bytes)

print("PSD exported to PNG via stream")
{{< /highlight >}}