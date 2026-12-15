# Wulfgaard Works | Storage and starter libraries

*Chance, with craftsmanship.*

## Installation-local storage

On startup, Wulfgaard Works locates ComfyUI's configured user directory and prepares shared installation-local storage. No workflow, model or network download is needed to install the starters.

```text
ComfyUI/user/                        # or configured --user-directory
  __wulfgaard_works/
    config.json
    initialization/
      assembler-demo.json
      assembler-essentials.json
    assembler/
      libraries/
        ASSEMBLER DEMO/
        ASSEMBLER ESSENTIALS/
        MY COLLECTION/
```

Current ComfyUI versions protect system-user directories from ordinary user-data HTTP endpoints. Older hosts use the same directory convention but may lack that protection. This is **shared operator-managed storage**, not private per-user storage. Anyone able to execute graphs on the installation may select collections here. Do not store sensitive information in these libraries.

The software and canonical sample assets remain in the custom-node package; installed collections remain in the configured user directory across ordinary updates. Neither ASSEMBLER node writes library files during execution. Lite in direct mode does not access libraries at all.

## Starter installation policy

A fresh installation creates a minimal `config.json` (`schema_version: 1`) and provisions the bundled DEMO and ESSENTIALS collections from explicit allowlists. Each starter has an independent initialization receipt. Existing collections, including empty ones, are preserved; missing files are never merged, repaired or replaced. Editing or deleting an installed collection is respected on later startups. Existing config and receipt files are not rewritten.

A receipt's state is `existing_collection` (an existing directory was preserved) or `installation_attempted` (the installer claimed its one-time attempt before copying). It is **not proof of a completed copy**. If startup is interrupted during copying, a partial or absent starter may remain; restore it manually if desired. A new starter can be installed without reinstalling an older deleted starter. Provisioning rejects links and reparse points below the configured user root and creates files exclusively, never overwriting them. These protections are for ordinary local use, not a sandbox against malicious concurrent filesystem changes by a local administrator.

## Add or restore a collection

1. Locate `__wulfgaard_works/assembler/libraries/` under your actual ComfyUI user directory.
2. Create a named folder for your own collection; copy in UTF-8 TXT wildcard files. Nested folders are supported. Use the exact collection folder name in ASSEMBLER's `library` input.
3. To restore a bundled starter, stop ComfyUI. If the installed collection exists, rename it to a unique backup name or move it outside the libraries directory. Copy the corresponding canonical folder from the software package's `example_libraries/` directory into `libraries/`. Leave the initialization receipt in place.
4. Start ComfyUI and execute the desired example. Keep your backup until you have verified the restored content.

The example workflows are distributed in `example_workflows/`, not copied into personal workflow folders. Open them in the ComfyUI template browser or load their JSON directly.

## Storage errors

An invalid configuration, unsupported schema, unsafe path, missing package asset or I/O failure can produce `Storage initialization incomplete` in the startup log. Instrument registration continues; inline composition and Lite direct mode remain available. A failure can stop provisioning of subsequent starters during that startup.

Read the reported path and problem before attempting repair. Preserve existing configuration and receipts; do not delete the entire Wulfgaard Works storage directory. Back up any affected files, correct the underlying issue and restart. For a malformed receipt or partial collection, use manual restoration rather than erasing receipts to trigger automatic copying. If you need assistance, include the exact warning, host version and package version in an issue (omit sensitive local information).

See [ASSEMBLER](ASSEMBLER.md) for grammar, library requirements and troubleshooting.

*Made by Wulfgaard Works.*
