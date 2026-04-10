# satview - Technical Analysis Report

**Initial review**: 2026-03-16
**Re-analysis**: 2026-03-17
**Scope**: Full codebase review — architecture, security, performance, code quality, observability

---

## Summary of Changes Since Initial Review

The codebase has undergone substantial improvement. Of the original 51 findings, **22 are fully resolved** and **8 are partially addressed**. 3 new findings were identified during re-analysis.

| Severity | Original | Remaining | New |
|----------|----------|-----------|-----|
| Critical | 3 | **0** | 0 |
| High | 6 | **1** | 0 |
| Medium | 29 | **14** | 2 |
| Low | 13 | **7** | 1 |
| **Total** | **51** | **22** | **3** |

### Major improvements
- Full test suite added (~70 tests across 6 test files)
- `.gitignore` added with credentials, data, and build artifacts excluded
- Parallel downloads via `ThreadPoolExecutor`
- Atomic writes: `.part` → rename for both zip downloads and GeoTIFF outputs
- Atomic `.SAFE` extraction: temp dir → rename on success
- Non-mutating reprojection: source `.jp2` files no longer modified in-place
- SCL score caching (`.scl_score` sidecar files)
- NoData-aware percentile normalization
- Bidirectional temporal gap fill (`--fill-gaps`)
- Global colour equalization (`--equalize`)
- `candidates_per_window` pre-filter (reduces unnecessary downloads by 10×)
- Shared downloads folder (eliminates duplicate downloads for overlapping AOIs)
- `--dry-run` mode
- `bin/status.py` cache inspection tool
- SAOCOM removed (eliminates a dead code branch and reduces scope)
- `DiskIngestor` dead class removed
- `xmltodict` unused dependency removed
- `download` config block corrected to proper nesting level
- Resume/checkpoint via `.processed` marker files
- Config validation for required keys at load time
- `--composite` mode for single-frame median compositing

---

## 1. Security

### 1.1 Credentials File Still on Disk

**File**: `resources/sentinel/apikey.txt`
**Severity**: Low *(was Critical)*
**Status**: Partially resolved

The file is now listed in `.gitignore`, preventing future commits. The file still exists on disk, which is acceptable for local use. If the file was ever committed to the repository history before the `.gitignore` was added, credentials should be rotated and history scrubbed with `git filter-branch` or BFG Repo-Cleaner.

**Recommendation**: Verify git history is clean. Consider migrating fully to environment variables (`COPERNICUS_USER`, `COPERNICUS_PASSWORD`) and deleting the file.

---

### 1.2 Unsafe Credential Parsing

**File**: `satview/ingestors/sentinel.py` — `connect()`
**Severity**: High *(unchanged)*
**Status**: Open

The credential loading function still parses shell `export` statements using string splitting, creating multiple fragile code paths. A file containing `export COPERNICUS_USER="user"` is parsed differently from `user\npassword` or `user password`. No sanitization is applied, and a malformed file will silently produce incorrect credentials.

**Recommendation**: Standardize on environment variables as the primary source. If file-based fallback is needed, use a simple two-line format (line 1 = user, line 2 = password) and document it explicitly. Remove the `export` parsing branch.

---

### 1.3 `.gitignore` Added ✅

**Status**: Resolved

`.gitignore` now covers credentials (`resources/sentinel/apikey.txt`), downloaded data (`data/`), Python bytecode, build artifacts, and `.env` files.

---

## 2. Testing

### 2.1 Test Suite Added ✅

**Status**: Resolved

A comprehensive test suite now exists with approximately 70 tests across 6 files:

| File | Tests | Coverage |
|------|-------|---------|
| `test_config.py` | 4 | Config loading, validation, missing keys |
| `test_quality.py` | 5 | SCL clear fraction scoring |
| `test_utils.py` | 6 | `p_normalize`, nodata masking |
| `test_animate.py` | 21 | Frame building, equalization, gap fill, coverage filtering |
| `test_ingestor.py` | 30+ | Decimation, paths, pending products, streaming, coverage checks |
| `test_sentinel.py` | 4 | `candidates_per_window` pre-filter |

**Remaining gaps**:
- No tests for `Sentinel1Ingestor.process()` or `Sentinel2Ingestor.process()` with real or fixture rasters
- No tests for `_run_snap_gpt()` (acceptable given subprocess complexity)
- No tests for the `--composite` code path in `animate.py`
- No tests for `bin/status.py`

---

## 3. Error Handling

### 3.1 Broad Exception Catch in Quality Scoring

**File**: `satview/ingestors/sentinel.py` — `_extract_and_score_scl()`
**Severity**: Medium *(was High)*
**Status**: Partially addressed

The catch clause `except (OSError, zipfile.BadZipFile, ValueError)` is now specific enough to cover expected failure modes. However, it still returns `0.0` for all of these, meaning a corrupted zip and a missing SCL band are treated identically. Disk-full conditions (`OSError: [Errno 28] No space left`) are silently absorbed and the product is treated as low-quality rather than triggering a hard failure.

**Recommendation**: Log at ERROR (not WARNING) for `OSError` variants that indicate infrastructure problems. Consider re-raising `OSError` with `errno.ENOSPC`.

---

### 3.2 Date Validation ✅

**Status**: Resolved

Both `bin/download.py` and `bin/animate.py` validate date format with `try/except` and check that `date_start <= date_end`.

---

### 3.3 Resource File Error Messages ✅

**Status**: Resolved

`_location_geom()` checks for file existence and provides actionable errors including available location names.

---

### 3.4 Subprocess Error Handling ✅

**Status**: Resolved

`_run_snap_gpt()` uses `capture_output=True`, logs stdout/stderr on failure, and raises `CalledProcessError`. SAOCOM (the second SNAP caller) has been removed.

---

### 3.5 Empty Results Exit Code ✅

**Status**: Resolved

`bin/download.py` exits with `sys.exit(1)` when no products are found for any mission.

---

### 3.6 Offline Products Can Block Indefinitely

**File**: `satview/ingestors/sentinel.py` — `download()`
**Severity**: Medium *(unchanged)*
**Status**: Open

When `retry_until_complete=True`, the loop retries up to `max_download_rounds` with `round_wait` seconds between rounds (default: 30 rounds × 1800s = 15 hours). There is no per-product timeout and no way to skip a product that never comes online.

**Recommendation**: Track first-seen-offline time per product. Skip products that have been offline longer than a configurable `lta_max_wait` (already defined in `_DOWNLOAD_DEFAULTS` at 90 minutes but not yet wired into the round loop).

---

## 4. Performance

### 4.1 Parallel Downloads ✅

**Status**: Resolved

`_download_online()` uses `ThreadPoolExecutor` with up to 4 concurrent workers and a `tqdm` progress bar with thread-safe byte counting.

---

### 4.2 SCL-Only Pre-Scoring ✅

**Status**: Resolved (significantly improved)

`_extract_and_score_scl()` extracts only files matching `_SCL_` from the zip without extracting the full product. Scores are cached in `.scl_score` sidecar files, so a product is never re-scored on repeat runs. The `candidates_per_window` pre-filter (default 3) further limits how many products are downloaded before scoring.

**Remaining gap**: The `.scl_score` cache is keyed only on product title. If a zip is deleted and later re-downloaded (e.g., after corruption), the stale cached score is used rather than re-scoring.

---

### 4.3 In-Memory Band Resampling

**File**: `bin/animate.py` — `read_bands()`
**Severity**: Medium *(unchanged)*
**Status**: Open

Full band arrays are loaded into memory before resampling. For a Sentinel-2 10m tile (10980×10980 pixels, 3 bands), this is ~360 MB per frame. With bidirectional gap fill enabled, all valid frames are held in memory simultaneously, which can reach several GB for multi-year animations.

**Recommendation**: Use rasterio's built-in `out_shape` parameter with `resampling=` to downsample on read. For gap fill, consider writing forward-filled frames to temp files rather than holding rasters in memory.

---

### 4.4 Quadratic Quality Decimation

**File**: `satview/ingestors/ingestor.py` — `decimate_by_quality()`
**Severity**: Low *(was Medium)*
**Status**: Open (low priority)

The `O(n·w)` complexity is not a practical concern for typical batch sizes (dozens to hundreds of products). No change needed until scale requires it.

---

### 4.5 No GeoJSON Caching

**File**: `satview/ingestors/ingestor.py` — `_location_geom()`
**Severity**: Low *(unchanged)*
**Status**: Open (low priority)

Location GeoJSON is re-read from disk on each call. For batch operations across many products at the same location, the overhead is measurable but minor.

---

## 5. Architecture & Code Quality

### 5.1 `Sentinel1Ingestor.process()` / `Sentinel2Ingestor.process()` Duplication

**File**: `satview/ingestors/sentinel.py`
**Severity**: Medium *(unchanged)*
**Status**: Open

The two `process()` implementations share the same outer structure (group by date, iterate over product groups, merge-and-crop per band, save log), differing only in band definitions and the S2-specific SCL handling. Approximately 150 lines of near-identical code.

**Recommendation**: Extract the common loop into `SentinelIngestor._process_groups()` with a `_band_files_for_group()` hook. Each subclass overrides only the hook.

---

### 5.2 SNAP Subprocess Duplication ✅

**Status**: Resolved (SAOCOM removed)

`_run_snap_gpt()` is now a single method on `SentinelIngestor`. With SAOCOM removed there is only one caller (`Sentinel1Ingestor._prepare_s1_product()`), so the duplication concern is moot.

---

### 5.3 Dependency Management ✅

**Status**: Partially resolved

`xmltodict` (unused after SAOCOM removal) has been removed. `setup.py` is now the single source of truth. `requests` is correctly placed in `extras_require["sentinel"]`.

**Remaining**: `requirements.txt` may still be out of sync if it exists. `bin/status.py` is not registered as a `console_scripts` entry point (see §10.1 below).

---

### 5.4 No Type Hints

**Severity**: Low *(unchanged)*
**Status**: Open

No type annotations on public APIs or utility functions. Not blocking, but would improve IDE support and maintainability.

---

### 5.5 CLI Entry Points ✅

**Status**: Resolved

`setup.py` registers `satview-download` and `satview-animate` as `console_scripts`.

---

## 6. Configuration Management

### 6.1 Config Schema Validation

**File**: `satview/config.py`
**Severity**: Medium *(was Medium)*
**Status**: Partially resolved

`load_config()` now validates that `paths.cache`, `paths.downloads`, and `paths.locations` are present, and checks for the `ingestors` key. Missing keys produce a `ValueError` with a clear message rather than a deep `KeyError`.

**Remaining gap**: Mission-specific keys (e.g., `ingestors.sentinel.api_key`, `sentinel_2.cloudcoverpercentage`) are not validated at load time. A missing or mistyped key still causes a `KeyError` deep in the call stack during the first API call.

**Recommendation**: Add validation for the full expected key tree, or use a dataclass/Pydantic model for config parsing.

---

### 6.2 Dual-Mode API Endpoints

**File**: `satview/ingestors/sentinel.py`
**Severity**: Low *(was Low)*
**Status**: Open

`_CATALOGUE_URL`, `_TOKEN_URL`, and `_DOWNLOAD_URL` are defined as module-level constants AND overridable via `config["ingestors"]["sentinel"]`. The constants serve as defaults but create a confusing dual source of truth.

**Recommendation**: Remove the module-level constants. Read exclusively from config, with the defaults defined in `_DOWNLOAD_DEFAULTS`-style dict.

---

### 6.3 Hardcoded Font Paths

**File**: `bin/animate.py` — `_get_font()`
**Severity**: Low *(unchanged)*
**Status**: Open

System font paths are hardcoded for Linux/macOS/Windows. Falls back to a bitmap font without warning.

---

## 7. Logging & Observability

### 7.1 API Request/Response Logging

**File**: `satview/ingestors/sentinel.py` — `query()`
**Severity**: Medium *(unchanged)*
**Status**: Partially addressed

`query()` now logs the total count of products returned (`"%d products listed"`). The filter string is logged at DEBUG level. Response latency and pagination depth are not logged.

---

### 7.2 Download Progress ✅

**Status**: Resolved

`tqdm` progress bar with live byte counts and thread-safe updates.

---

### 7.3 Subprocess Output Captured ✅

**Status**: Resolved

`_run_snap_gpt()` captures and logs stdout/stderr on failure.

---

### 7.4 No Timing Instrumentation

**Severity**: Medium *(unchanged)*
**Status**: Open

No elapsed-time logging for any pipeline phase (query, download, SCL scoring, processing, animation). Identifying bottlenecks requires external profiling.

**Recommendation**: Log elapsed time at INFO level for each major phase. A simple `time.time()` wrapper on the key calls is sufficient.

---

### 7.5 No Structured Logging

**Severity**: Low *(unchanged)*
**Status**: Open

Logs are unstructured text. Not blocking for current use.

---

## 8. Robustness & Edge Cases

### 8.1 Partial Download Corruption ✅

**Status**: Resolved

Downloads write to `<title>.zip.part` and atomically rename to `.zip` on completion. GeoTIFF outputs write to `<band>.tif.part` and rename on completion. `.SAFE` extraction uses a temp directory and renames on success. Source `.jp2` files are no longer modified in-place (reprojection operates on temp copies).

---

### 8.2 No Disk Space Checks

**Severity**: Medium *(unchanged)*
**Status**: Open

No pre-flight check before download or extraction. A 800 MB compressed / 5 GB extracted Sentinel-2 product can silently fail mid-stream if disk is full. The `available_memory()` utility exists but `shutil.disk_usage()` is not used.

**Recommendation**: Before starting a download batch, estimate required space (sum of `size` fields from query results) and check against available disk space with a configurable safety margin.

---

### 8.3 Single-Day Date Ranges

**Severity**: Low *(unchanged)*
**Status**: Open (low priority)

Edge case: if `date_start == date_end`, the API query uses the same date for both bounds with `T00:00:00.000Z` and `T23:59:59.999Z`, which works correctly. No change needed.

---

### 8.4 Location Glob Ambiguity

**File**: `bin/download.py`, `bin/animate.py`
**Severity**: Low *(was Low)*
**Status**: Partially resolved

Both scripts now use `loc_id + "_*.geojson"` (underscore separator), preventing `"2"` from matching `"25_..."`. An exact-match fallback also exists in `animate.py`. The improvement is meaningful in practice.

---

## 9. Missing Features

### 9.1 Resume/Checkpoint Support ✅

**Status**: Resolved

`.processed` marker files are written after each product is processed in streaming mode. `_pending_products()` checks for these markers in addition to `.zip` files, so interrupted runs skip already-processed products.

---

### 9.2 Dry-Run Mode ✅

**Status**: Resolved

`--dry-run` flag added to `bin/download.py`. Queries the catalogue, applies pre-filters, and logs what would be downloaded without downloading.

---

### 9.3 Output Metadata

**Severity**: Medium *(unchanged)*
**Status**: Open

Processed product directories contain only band TIFs and an SCL TIF. No sidecar file records the source product ID, download date, processing parameters, or quality score.

**Recommendation**: Write a `metadata.json` sidecar in each product directory during `process()`.

---

### 9.4 Multi-Location Batch Processing

**Severity**: Medium *(unchanged)*
**Status**: Open

CLI accepts one location ID per invocation. Monitoring campaigns over many locations require external shell loops.

---

### 9.5 Cloud-Optimized GeoTIFF Output

**Severity**: Low *(unchanged)*
**Status**: Open

Standard GeoTIFF output only. Not blocking for local use.

---

## 10. New Findings

### 10.1 `bin/status.py` Not Registered as Entry Point

**Severity**: Low

`bin/status.py` was added as a cache inspection tool but is not listed in `setup.py`'s `scripts` or `console_scripts`. It can only be run as `python bin/status.py`.

**Recommendation**: Add to `setup.py`:
```python
scripts=["bin/download.py", "bin/animate.py", "bin/status.py"],
# and
"satview-status=bin.status:main",
```

---

### 10.2 Gap-Fill Stores All Rasters in Memory

**File**: `bin/animate.py` — `build_frames()` with `fill_gaps=True`
**Severity**: Medium

The bidirectional gap-fill path collects all valid rasters in a Python list before the backward pass. For a large AOI (e.g., 4000×4000 pixels) with 3 bands and 50 monthly frames, this is `4000 × 4000 × 3 × 4 bytes × 50 ≈ 9.6 GB` of RAM. The single-pass path (no equalize, no gap fill) does not have this problem.

**Recommendation**: For the forward pass, write each gap-filled raster to a temp `.npy` file rather than keeping it in a list. The backward pass memory-maps them in reverse. This caps peak RAM at 2 rasters simultaneously.

---

### 10.3 SCL Score Cache Can Become Stale

**File**: `satview/ingestors/sentinel.py` — `_extract_and_score_scl()`
**Severity**: Low

`.scl_score` files are never invalidated. If a zip is deleted (e.g., via `--cleanup`) and later re-downloaded (perhaps from a different source or after a reprocessing event), the cached score from the previous zip is used without re-scoring.

**Recommendation**: Include the zip file's size or modification time as a cache key in the `.scl_score` file. On cache hit, verify the key still matches before trusting the cached value.

---

## 11. Improvement Roadmap

### Phase 1 — Security & Stability (remaining)
1. ~~Remove plaintext credentials from VCS~~ *(gitignored)* — verify history is clean; rotate if unsure
2. Simplify credential loading — remove `export` parsing, document two-line format
3. Complete config schema validation for mission-specific keys
4. Add disk-space pre-flight check before download batches
5. Wire `lta_max_wait` into per-product offline timeout in the round loop

### Phase 2 — Performance & Memory
1. Windowed / downsampled reads in `read_bands()` for large tiles
2. Temp-file-based gap fill to bound peak RAM usage (finding 10.2)
3. GeoJSON instance caching in `Ingestor`

### Phase 3 — Code Quality
1. Extract common `process()` loop from `Sentinel1Ingestor` / `Sentinel2Ingestor`
2. Add type hints to public APIs (`ingestor.py`, `utils.py`, `sentinel.py`)
3. Consolidate API URL constants — config only, no module-level duplicates
4. Register `bin/status.py` in `setup.py`
5. Add timing instrumentation for major pipeline phases

### Phase 4 — Features (ongoing)
1. Output `metadata.json` sidecar per processed product
2. Multi-location batch mode (`--loc-id LP1 LP2 ...`)
3. COG output option
4. SCL cache invalidation by zip size/mtime (finding 10.3)
