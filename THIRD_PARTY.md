# Asset sources and attribution

The [MIT License](LICENSE) covers original project software and documentation. Third-party designs, product identifiers, trademarks and supplied materials retain their respective rights. The manufacturers do not sponsor or endorse this project. Vendor CAD downloads and product photographs are excluded from the repository.

## Motor references

- [Unitree S288](https://shop.unitree.com/products/brushless-digital-servo) uses a reference STEP and dimensions from the J288/S288 servo manual, page 2. The housing details are reconstructed.
- [Unitree GO-M8010-6](https://shop.unitree.com/products/go1-motor) uses the vendor STEP and the GO-M8010-6 Development Manual v1.0.
- [RoboMaster M2006](https://www.robomaster.com/zh-CN/products/components/general/M2006), [M3508](https://www.robomaster.com/zh-CN/products/components/general/M3508) and [GM6020](https://www.robomaster.com/zh-CN/products/components/general/GM6020) use the official product specifications and CAD downloads. Exact revisions are identified in the [source helper](dji/tools/sources.py).
- The 24 V RoboMaster Snail 2305 uses the product STEP, its Brushless DC Motor User Guide and a [vendor photograph](https://rm-static.djicdn.com/tem/17348/a0a0a5bd7e91e1571642651060230873.jpg) as a visual reference. The loaded bench capture was made at 11.8 V.
- The motor textures are procedurally generated. Markings use the system Lato font. Font files are excluded.

## Rug

NVIDIA created [textileDecor_rug_a01](scenes/rug/sm_textileDecor_rug_a01_01.usda), part of [NVIDIA SimReady Assets](https://huggingface.co/datasets/nvidia/simready-assets), under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). A [license copy](scenes/rug/LICENSE.txt) is included.

The source package ID is `simready.hf.nvidia.simready-assets.textileDecor_rug_a01.2026.11.12_070315207682`. The project redistributes the runtime layers, geometry and full-resolution textures with their original paths within the asset. Duplicate source files and packaging metadata are omitted. The scene adds lighting, cameras and motors. The rug also appears in the rendered tour and its preview. NVIDIA MDL files retain their own notices.
