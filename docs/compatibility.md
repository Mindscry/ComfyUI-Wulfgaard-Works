# Compatibility & Validation

## ASSEMBLER — Phase I validation (v0.10.0 development)

The standalone parser, TXT ingestion, deterministic resolution, manual overrides, both node adapters and first-start storage have been accepted on the maintainer's Windows ComfyUI installation. The full and Lite nodes were tested in CREATE, with separate composition and image-generation seeds. The maintainer recorded all 14 full-node live checks and seven storage checks as passing, and signed off the Lite interface after a panel layout correction. The original acceptance checklists are retained in the repository's Git history.

The tested cross-environment fixtures include inline and nested choices and the DEMO library with manual overrides at seed 42. Storage validation covered fresh and existing installations, repeated startup, edited and deleted collections, invalid configuration and restoration. The failure warning leaves all five instruments registered. These observations do not establish compatibility with every host, operating system or Python RNG implementation.

The ESSENTIALS distribution assets have passed automated grammar, reference, resolution and provisioning tests, including a model-free Lite example. Real frontend import, fresh distribution installation and final v0.10.0 Registry validation remain release gates. The exact current host versions and final regression matrix will be recorded with publication.

## v0.9.0 — Public Release Validation

The initial public release retains the validated v0.8.0 functional implementation.

Release-specific validation completed successfully, including Registry validation, distribution packaging, automated regression testing, clean installation, example workflow execution and frontend presentation.

No functional changes or additional runtime dependencies were introduced.

## Wulfgaard Works — Resolution Instruments v0.8.0

### Validated ComfyUI Environment

| Component | Validated Version |
|---|---|
| ComfyUI | 0.46.0 |
| ComfyUI Frontend | 1.59.6 |
| Python | 3.13.14 |
| Operating System | Windows 11 |
| GPU | NVIDIA GeForce RTX 4080 |

### Automated Regression Environments

| Operating System | Python | Node.js | Result |
|---|---|---|---|
| Ubuntu | 3.12 | 24 | Passed |
| Ubuntu | 3.13 | 24 | Passed |
| Windows | 3.12 | 24 | Passed |
| Windows | 3.13 | 24 | Passed |

### Distribution Validation

- Comfy Registry configuration and security validation passed.
- Distribution archive reconciled against committed source.
- Clean installation acceptance testing passed.
- All three Resolution Instruments registered and executed successfully.
- Example workflows and native template discovery verified.
- No additional runtime Python dependencies required.

### Compatibility Policy

The environments listed above represent tested configurations, not minimum system requirements or an exhaustive compatibility guarantee.

Wulfgaard Works uses native ComfyUI interfaces wherever practical. Compatibility with other environments and frontend versions may vary.
