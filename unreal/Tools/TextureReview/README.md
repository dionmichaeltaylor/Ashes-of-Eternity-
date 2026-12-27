# TextureReview

Read-only source checks before artist review. Use the creature-specific atlas
audit for its channel conventions and AssetQualityGate for package evidence.
This tool assigns no approval, license clearance, PBR certification or Unreal
import settings. No engine APIs. Tested with Python 3.12, Pillow 13 and NumPy 2.

In an activated standalone virtual environment from this directory:

    python -m pip install -r requirements.txt
    python -m unittest -v test_texture
    python texture.py /path/to/private/candidate.texture.json

Copy example.json alongside a private PNG and replace every value. Example
metadata describes the synthetic 4x4 fixture built in a temporary folder by
the tests. No binary is required in the repository. Keep private maps,
provenance, receipts and sidecars out of public commits.

* file is a sibling filename. width and height are exact positive pixel counts.
  Use static 8-bit L, RGB or RGBA PNG up to 8192 per side with explicit alpha
  if needed. Palette, tRNS and 16-bit inputs need a separate review path.
* role and space specify intended sampling. Use color with sRGB for display
  colors, mask with linear for single or packed data, normal with linear
  for full RGB tangent vectors. No ORM channel layout is assumed. Embedded
  ICC profiles trigger manual review. Tags cannot establish actual encoding.
* creator, source, license and evidence are required strings. Cite the original
  source and a stable private rights record. The CLI checks completeness only.
* tileable enables opposite-edge comparisons in stored byte space including
  alpha. For each axis the report shows the maximum channel mean absolute
  difference and the largest individual difference, normalized to [0,1].
  Mean above 0.08 flags review. This heuristic can miss localized seams or
  flag natural variation. Inspect a repeated grid at intended mip levels.
* Normal RGB is decoded as 2*byte/255 - 1. Any length outside 0.9–1.1 or
  Z below -0.01 raises a finding. Include valid padding. Two-channel normals,
  Y orientation, UV splits and tangent basis require separate inspection.

Exit 0 means no flagged checks, 1 means findings (JSON stdout), 2 means input
or invocation error (stderr). Thresholds are review defaults. Inspect color,
normal orientation, tiling, compression and cost in the UE 5.9 project at
the gameplay camera before staging. No engine or visual test is implied.
