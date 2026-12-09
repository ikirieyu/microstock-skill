# VectorCraft Microstock Studio (`vectorcraft-microstock`)

An end-to-end AI agent skill for researching high-demand commercial topics, drawing clean **non-AI-slop vector illustrations** in **VectorCraft** via MCP (`vectorcraft-cli mcp`), running mandatory visual QA revision loops, exporting **microstock-compliant EPS 9 (`PostScript Level 2`) + JPG + AI + EPS-only ZIP** packages, and generating bulk metadata CSVs for **Adobe Stock**, **Shutterstock**, **Vecteezy**, and **VectorStock** plus a unified `metadata.txt`.

---

## Visual Showcase (Sample Outputs)

All examples below were generated purely in code via VectorCraft MCP (opaque vector paths, expanded strokes & outlined typography, zero raster blurs or transparency effects) and verified cleanly against all 4 platform specs:

### UI/UX Icon Systems (2027 Trends)
| AI Agent Squircle Tiles (`1:1`, 16.0 MP) | Bento Spatial UI Kit (`2:1`, 15.68 MP) |
| :---: | :---: |
| ![AI Agent Squircle Icons](examples/previews/01_ui_ai_agent_squircle.png) | ![Bento Spatial UI Kit](examples/previews/02_ui_bento_spatial_kit.png) |

| Cybersecurity Dark-Mode UI (`16:9`, 16.0 MP) | Cloud DevOps Isometric 2.5D (`21:9`, 15.48 MP) |
| :---: | :---: |
| ![Cybersecurity Dark UI Icons](examples/previews/03_ui_cybersec_dark.png) | ![Cloud Isometric Icons](examples/previews/04_ui_cloud_isometric.png) |

### Seasonal & Seamless Commercial Collections
| Ramadan 2027 Arch Banner (`21:9`, 15.48 MP) | Moroccan Zellij Seamless Tile (`1:1`, 16.0 MP) |
| :---: | :---: |
| ![Ramadan 2027 Hero Banner](examples/previews/05_ramadan_2027_hero_banner.png) | ![Zellij Seamless Pattern](examples/previews/06_ramadan_2027_zellij_tile.png) |

| Lunar New Year 2027 Paper-Cut (`3:4`, 16.15 MP) | New Year 2027 Isometric Stage (`16:9`, 16.0 MP) |
| :---: | :---: |
| ![Lunar 2027 Paper-Cut Arch](examples/previews/07_lunar_2027_papercut_arch.png) | ![New Year 2027 Isometric](examples/previews/08_newyear_2027_isometric.png) |

---

## Core Capabilities

1. **Pre-Draw Commercial Market Research**
   - Always researches high-demand commercial niches and seasonal buying windows (1–3 months ahead) before drawing anything.
2. **Anti-AI-Slop Vector Craft**
   - Uses clean Bezier anatomy, Pathfinder boolean cutouts (`minusFront`, `unite`, `intersect`), cel-shaded planes, and strict zero-raster rules (no `blur.*`, no drop-shadow filters, no semi-transparent paths).
   - Automatic text outlining (`type.createOutlines`) and stroke expansion (`object.path.outlineStroke`).
3. **Design-Driven Adaptive Canvas Sizing**
   - Automatically matches artboard ratio to each design (`1:1`, `16:9`, `21:9`, `3:4`, `9:16`, `3:2`, `5:7`, `3:1`, `4:3`, `5:4`) while targeting **`15.0–24.0 MP`** so every asset passes **all 4 agencies simultaneously** without cropping or stretching.
4. **1-Command 10-Design Diversity Matrix**
   - Generates 10 completely distinct designs from a single theme by varying all 5 axes: sub-concept/buyer, art style, canvas ratio, color palette, and focal composition (preventing *similar content* rejections).
5. **Iterative Visual QA & EPS Roundtrip Verification**
   - Renders `qa/preview_v1.png` / `v2.png` for visual inspection and runs headless EPS PostScript Level 2 roundtrip rendering via [`scripts/package_and_verify.py`](scripts/package_and_verify.py).
6. **Microstock Standard Export & Automated Packaging**
   - Exports `.vectorcraft` master, **EPS 9 (`%%LanguageLevel: 2`, RGB, no TIFF preview)**, **RGB JPG (quality 95 with embedded APP1 XMP + APP13 IPTC)**, **PDF-compatible `.ai`**, and **`<slug>.zip` containing only `<slug>.eps` at archive root**.
7. **4-Agency Bulk Metadata Generator**
   - [`scripts/generate_metadata.py`](scripts/generate_metadata.py) validates character/keyword/category limits and outputs:
     - `adobestock.csv` (`Filename,Title,Keywords,Category,Releases`)
     - `shutterstock.csv` (`Filename,Description,Keywords,Categories,Illustration,Mature Content,Editorial`)
     - `vecteezy.csv` (`Filename,Title,Keywords,License` — 4-column unquoted header, `QUOTE_ALL` data rows, lowercase `"pro"`/`"free"`, UTF-8 without BOM)
     - `vectorstock.csv` (`Filename,Title,Description,Keywords,Categories`)
     - `metadata.txt` (unified copy-paste reference for all assets)

---

## Repository Structure

```text
microstock-skill/
├── SKILL.md                               # Main agent skill instructions & workflow
├── README.md                              # Documentation & showcase
├── references/
│   ├── anti-ai-slop-vector-craft.md       # Clean Bezier/Pathfinder & zero-raster craft rules
│   ├── microstock-platforms.md            # Adaptive sizing & 4-platform technical/CSV specs
│   └── vectorcraft-mcp-cheatsheet.md      # VectorCraft MCP commands, gradients & export options
├── scripts/
│   ├── fit_canvas_to_design.py            # Fit artboard cleanly + proportional MP scaling
│   ├── generate_metadata.py               # Validated CSVs + metadata.txt + JPG XMP/IPTC embedder
│   ├── launch_vectorcraft_mcp.ps1         # Optional live GUI launcher (--control 7979)
│   └── package_and_verify.py              # Single/batch EPS/JPG/AI/ZIP verifier + EPS roundtrip
└── examples/
    ├── previews/                          # 8 PNG renders across 4 themes
    ├── sample_asset/                      # Complete deliverable set (.vectorcraft, .eps, .jpg, .ai, .zip)
    └── sample_metadata/                   # Real 10-row CSVs + consolidated metadata.txt
```

---

## Quick Setup & Installation

### 1. Install the Skill into Your Workspace
Clone this repository into your workspace's `.agents/skills/` folder:

```bash
git clone https://github.com/ikirieyu/microstock-skill.git .agents/skills/vectorcraft-microstock
```

### 2. Configure VectorCraft MCP
Register VectorCraft CLI in your agent MCP configuration (`~/.gemini/config/mcp_config.json` or equivalent):

```json
{
  "mcpServers": {
    "vectorcraft": {
      "command": "C:\\Program Files\\ArtCraft\\VectorCraft\\vectorcraft-cli.exe",
      "args": ["mcp"]
    }
  }
}
```

- **Live preview mode (optional):** Run [`scripts/launch_vectorcraft_mcp.ps1`](scripts/launch_vectorcraft_mcp.ps1) to watch drawings execute live inside the VectorCraft GUI (`--control 7979`).
- **Headless mode:** Without the GUI running, `vectorcraft-cli.exe mcp` automatically runs cleanly in `--headless` mode.

---

## CLI Verification & Metadata Usage

### Verify Single Asset or Full 10-Asset Batch
```bash
# Single asset
python scripts/package_and_verify.py --dir ./my_asset --slug my_asset --render-check

# Batch of 10 designs
python scripts/package_and_verify.py --batch-root ./ui_ux_icons_2027 --render-check
```

### Generate 4 CSVs + `metadata.txt` + JPEG XMP/IPTC
```bash
python scripts/generate_metadata.py \
  --input ./ui_ux_icons_2027/metadata/batch_meta.json \
  --out-dir ./ui_ux_icons_2027/metadata
```

See real generated samples inside [`examples/sample_asset/`](examples/sample_asset/) and [`examples/sample_metadata/`](examples/sample_metadata/).

---

## Platform Technical Compatibility Matrix

| Requirement | Adobe Stock | Shutterstock | Vecteezy | VectorStock |
| :--- | :--- | :--- | :--- | :--- |
| **Artboard / Vector Size** | `15–65 MP` | `4–25 MP` bbox | `4–25 MP` | `>= 1000 px` |
| **EPS Standard** | Level 2 (EPS 9 compat) | Level 2 (EPS 9 compat) | Level 2 (EPS 9 compat) | Level 2 (EPS 9 compat) |
| **Color Space** | RGB (`sRGB`) | RGB (`sRGB`) | RGB (`sRGB`) | RGB (`sRGB`) |
| **Max Filename / Slug** | `<= 30` chars (`<= 26` slug) | Clean alphanumeric + `_/-` | No spaces | Matching `.zip` + `.jpg` |
| **Upload Package** | `.eps` or `.ai` | `.eps` | `.eps` | `.zip` (EPS-only) + `.jpg` |
| **Metadata Import** | `adobestock.csv` | `shutterstock.csv` | `vecteezy.csv` | XMP/IPTC in `.jpg` + `vectorstock.csv` / `metadata.txt` |

---

## License

Skill instructions and automation scripts are provided for microstock contributor workflows. Sample vector assets in `examples/` are included as demonstration outputs of this skill.
