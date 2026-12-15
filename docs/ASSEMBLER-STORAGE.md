# Wulfgaard Works | Storage and starter libraries

*Chance, with craftsmanship.*

## Installation-local storage

At custom-node package startup, Wulfgaard Works locates ComfyUI's configured
user directory and prepares a shared, installation-local storage area. No
workflow or model needs to execute to install a starter library.

```text
ComfyUI/user/                         # or the configured --user-directory
  __wulfgaard_works/
    config.json
    initialization/
      assembler-demo.json
    assembler/
      libraries/
        ASSEMBLER DEMO/
          appearance/hair/color.txt
          environment/weather.txt
          wardrobe/formal.txt
```

The `__wulfgaard_works` location is a system-user directory on current
ComfyUI versions. Older hosts with only `get_user_directory()` use the same
folder convention, but may not offer the same HTTP protection. Collections
are shared with other users who can execute graphs on the installation; this
is not private per-user storage. Do not put sensitive information here.

Software and canonical sample assets remain under the custom-node package.
Your installed libraries remain under the configured user directory across
ordinary package updates. The engine and its node adapters are still read-only
at execution time, and Lite direct mode performs no library access. Startup
provisioning is a separate operation, not a consequence of running a prompt.

## First-start policy

- A fresh installation creates the storage directories and a minimal
  `config.json` with `schema_version: 1`.
- Only explicitly allowlisted, bundled TXT sample files are installed, byte
  for byte. No third-party wildcard archives, scripts, embeddings or downloads
  are processed. ASSEMBLER DEMO is the only starter enabled in Phase I-F1.
- An existing collection, even an empty one, is preserved in its entirety.
  Missing files are not merged, repaired or replaced.
- An initialization receipt for each starter records that the installation
  was attempted or an existing collection was preserved. It is created
  exclusively before copying any starter files. Subsequent startups leave
  the receipt and collection untouched, even if the collection was edited
  or removed. A future starter may use a new independent receipt.
- Existing config files are not rewritten. Unsupported or invalid config or
  receipt contents produce a startup warning rather than being replaced.
- If initialization fails, node registration still succeeds. The startup log
  identifies the storage problem. Inline composition remains available.

The receipt is an attempt record, **not a guarantee of a completed copy**.
If a disk error or interrupted startup occurs during copying, a partial
collection or a receipt without a collection can remain. Automatic retries
would risk restoring intentionally deleted content, so the initializer does
not attempt repair. Restore the sample manually if desired, as described below.

The trusted root is ComfyUI's configured user directory. Extension-managed
paths reject symlinks and Windows reparse points; files are created with
exclusive creation rather than overwriting or following existing entries.
These protections are for ordinary local operator-managed use, not a sandbox
against malicious concurrent filesystem changes by a local administrator.

## Using and restoring libraries

Set the ASSEMBLER library field to `ASSEMBLER DEMO` to use the bundled sample.
The example workflows are available under the extension's `example_workflows/`
directory; they are not copied into personal workflow directories.

To install your own collection, create a separate folder beneath
`__wulfgaard_works/assembler/libraries/` and place your UTF-8 TXT files inside
it. Nested folders are supported. Use the collection folder's exact name in
ASSEMBLER. To restore the original demo, back up or rename your existing demo
folder if present, then manually copy `example_libraries/ASSEMBLER DEMO` from
the software package to the libraries directory. Leave the receipt in place.

## Phase I-F1 live acceptance (development)

Run the focused suite from the repository root:

```powershell
python -m unittest discover -s tests -p "test_storage_bootstrap.py" -v
python -m unittest discover -s tests
python -m unittest test_banner
node tests/test_assembler_preview.cjs
node tests/test_assembler_lite.cjs
node tests/test_readout.cjs
```

The focused tests use temporary directories and simulated host APIs. The
remaining live gate verifies actual ComfyUI startup and the distribution assets.
Do not delete any user libraries to perform these checks.

1. PASS - **Existing installation:** With ComfyUI stopped, note the installed demo
   contents and any other collections. Start ComfyUI. The new `config.json`
   and `initialization/assembler-demo.json` should exist. Existing demo and
   other library files must be unchanged. If the demo was already installed,
   the receipt state should be `existing_collection`.
2. PASS - **Fresh installation:** Stop ComfyUI. Rename the entire existing
   `__wulfgaard_works` folder to a unique backup name in the same user
   directory. Do not overwrite any existing backup. Start ComfyUI and verify
   a new system directory, config, receipt and the three demo TXT files.
   The receipt state should be `installation_attempted`. Confirm five nodes
   register and the library example produces the expected seed-42 output:
   `A young woman with silver hair, wearing a white suit, under snow.`
3. PASS - **Idempotence:** Record the new config and receipt modification times. Stop
   and start ComfyUI; confirm their contents and times remain unchanged.
4. PASS - **User modifications:** In this disposable test installation only, edit
   the demo's `appearance/hair/color.txt` and restart. The edit must persist.
5. PASS - **Deletion policy:** With ComfyUI stopped, move the test demo folder out of
   the libraries directory (keep it as a backup). Restart. The demo must not
   reappear; the receipt should remain. Inline composition must still work.
6. PASS - **Failure isolation:** Optional on the disposable test root: stop ComfyUI,
   rename `config.json` and replace it with a file containing invalid JSON.
   Restart. Expect a Wulfgaard Works storage warning, no repair of the invalid
   config, and all five nodes available. Do not perform this on production data.
7. Pass - **Restore:** Stop ComfyUI. Rename the disposable system directory to a
   unique test-backup name, then rename the original system-directory backup
   to `__wulfgaard_works`. Start ComfyUI and confirm your actual libraries
   remain usable. Retain the backups until satisfied.

No registry publication or version increment is part of F1. ESSENTIALS will
be authored separately from the historical compatibility corpus and receive
its own starter ID and receipt before release.

Made by Wulfgaard Works.  
*Modern technology. Old-fashioned craftsmanship.*
