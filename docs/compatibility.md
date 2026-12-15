# Compatibility & Validation

## v0.10.0 — ASSEMBLER Phase I validation

The standalone parser, TXT ingestion, deterministic resolution, manual overrides, both node adapters and first-start storage have been accepted on the maintainer's Windows ComfyUI installation. The full and Lite nodes were tested in CREATE, with separate composition and image-generation seeds. The maintainer recorded all 14 full-node live checks and seven storage checks as passing, and signed off the Lite interface after a panel layout correction. The original acceptance checklists are retained in the repository's Git history.

The tested cross-environment fixtures include inline and nested choices and the DEMO library with manual overrides at seed 42. Storage validation covered fresh and existing installations, repeated startup, edited and deleted collections, invalid configuration and restoration. The failure warning leaves all five instruments registered. These observations do not establish compatibility with every host, operating system or Python RNG implementation.

The ESSENTIALS distribution assets passed automated grammar, reference, resolution and provisioning tests. The maintainer reported successful F2 local acceptance and additional multi-tab stress testing. Fresh installation and persistence were tested against a disposable storage root in the earlier F1 acceptance; final Registry archive installation is a separate release gate.

### Pre-release CI baseline

Commit `8f7a27cf644663b1c1b64b0a89aa0a05af7ea7a3` (F2) passed the Regression Tests workflow on Ubuntu and Windows with Python 3.12 and 3.13, using Node.js 24. The run included the 238-test Python discovery suite, console branding and the Resolution JavaScript regression. The two ASSEMBLER JavaScript suites passed separately during local acceptance; the v0.10.0 release candidate adds both to the CI workflow. Windows symlink-dependent checks may skip when the platform disallows symlink creation. The previous Windows CI failure was corrected by canonicalizing the test fixture's temporary root; production provisioning behavior was unchanged.

The final versioned commit must pass the expanded matrix, Registry validation, archive inspection and clean-install smoke tests before publication. The historical host versions below describe v0.8.0 validation, not a newly measured v0.10.0 environment.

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
