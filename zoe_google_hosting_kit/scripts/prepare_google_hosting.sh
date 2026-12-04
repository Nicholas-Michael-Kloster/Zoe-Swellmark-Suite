#!/usr/bin/env bash
# ==============================================================================
# prepare_google_hosting.sh
# Hardened zero-downtime dual-host preparation script for Firebase Hosting
# and optional scoped Google Sites Full-Page Embed support.
# ==============================================================================

set -euo pipefail

TARGET_DIR="."
PROJECT_ID="nuclide-research-web"
CUSTOM_DOMAIN="nuclide-research.com"
BUILD_DIR=""
BUILD_DIR_EXPLICIT="false"
ALLOW_SITES_EMBED="false"
DRY_RUN="false"
KEEP_GH_PAGES="true"
DUAL_HOST_EXPLICIT="false"
CUTOVER_REMOVE_GH_PAGES="false"
CONFIRM_DNS_VERIFIED="false"
MODE="prepare"
PREVIEW_SET="false"
DEPLOY_SET="false"

usage() {
  cat <<'EOF'
Usage: ./scripts/prepare_google_hosting.sh [options]

Options:
  --target-dir <dir>           Target repository directory (default: .)
  --project <id>               Firebase / GCP project ID (default: nuclide-research-web)
  --domain <domain>            Primary custom domain (default: nuclide-research.com)
  --build-dir <dir>            Static output directory relative to --target-dir (auto-detected if omitted)
  --allow-sites-embed          Keep ** and /buy/** at frame-ancestors 'self' and allow Google Sites
                               framing ONLY on the 7 designated interactive showcase routes
  --dry-run                    Audit target and print plan with zero writes in --target-dir
  --dual-host                  Keep CNAME and .nojekyll intact for GitHub Pages (default)
  --cutover-remove-gh-pages    Archive and remove CNAME / .nojekyll (requires --confirm-dns-verified)
  --confirm-dns-verified       Operator confirmation that DNS and TLS cutover are verified
  --preview                    Deploy Firebase Hosting preview channel after preparation
  --deploy                     Deploy Firebase Hosting live channel after preparation
  -h, --help                   Show this help message and exit 0
EOF
}

require_arg_value() {
  local flag_name="$1"
  local remaining="$2"
  local val="${3:-}"
  if [[ "$remaining" -lt 2 || -z "$val" || "$val" == -* ]]; then
    echo "[ERROR] Option ${flag_name} requires a non-empty value." >&2
    usage >&2
    exit 1
  fi
}

while [[ $# -gt 0 ]]; do
  case "$1" in
    --target-dir)
      require_arg_value "$1" "$#" "${2:-}"
      TARGET_DIR="$2"
      shift 2
      ;;
    --project)
      require_arg_value "$1" "$#" "${2:-}"
      PROJECT_ID="$2"
      shift 2
      ;;
    --domain)
      require_arg_value "$1" "$#" "${2:-}"
      CUSTOM_DOMAIN="$2"
      shift 2
      ;;
    --build-dir)
      require_arg_value "$1" "$#" "${2:-}"
      BUILD_DIR="$2"
      BUILD_DIR_EXPLICIT="true"
      shift 2
      ;;
    --allow-sites-embed)
      ALLOW_SITES_EMBED="true"
      shift
      ;;
    --dry-run)
      DRY_RUN="true"
      shift
      ;;
    --dual-host)
      DUAL_HOST_EXPLICIT="true"
      KEEP_GH_PAGES="true"
      shift
      ;;
    --cutover-remove-gh-pages)
      CUTOVER_REMOVE_GH_PAGES="true"
      shift
      ;;
    --confirm-dns-verified)
      CONFIRM_DNS_VERIFIED="true"
      shift
      ;;
    --preview)
      PREVIEW_SET="true"
      MODE="preview"
      shift
      ;;
    --deploy)
      DEPLOY_SET="true"
      MODE="deploy"
      shift
      ;;
    -h|--help)
      usage
      exit 0
      ;;
    *)
      echo "[ERROR] Unknown argument: $1" >&2
      usage >&2
      exit 1
      ;;
  esac
done

# Validate conflicting mode flags (Exit 1)
if [[ "$PREVIEW_SET" == "true" && "$DEPLOY_SET" == "true" ]]; then
  echo "[ERROR] Conflicting flags: --preview and --deploy cannot be used together." >&2
  exit 1
fi

if [[ "$DUAL_HOST_EXPLICIT" == "true" && "$CUTOVER_REMOVE_GH_PAGES" == "true" ]]; then
  echo "[ERROR] Conflicting flags: --dual-host and --cutover-remove-gh-pages cannot be used together." >&2
  exit 1
fi

# Validate cutover dual-flag safety gate BEFORE any writes (Exit 2)
if [[ "$CUTOVER_REMOVE_GH_PAGES" == "true" && "$CONFIRM_DNS_VERIFIED" == "false" ]]; then
  echo "[ERROR] Refusing cutover: --cutover-remove-gh-pages requires --confirm-dns-verified. No files were modified." >&2
  exit 2
fi

if [[ "$CONFIRM_DNS_VERIFIED" == "true" && "$CUTOVER_REMOVE_GH_PAGES" == "false" ]]; then
  echo "[ERROR] Refusing cutover: --confirm-dns-verified must be paired with --cutover-remove-gh-pages. No files were modified." >&2
  exit 2
fi

if [[ "$CUTOVER_REMOVE_GH_PAGES" == "true" && "$CONFIRM_DNS_VERIFIED" == "true" ]]; then
  KEEP_GH_PAGES="false"
fi

# Validate --project and --domain format (Exit 1)
if [[ ! "$PROJECT_ID" =~ ^[a-zA-Z0-9][a-zA-Z0-9-]*$ ]]; then
  echo "[ERROR] Invalid --project '${PROJECT_ID}': must match ^[a-zA-Z0-9][a-zA-Z0-9-]*$." >&2
  exit 1
fi

if [[ ! "$CUSTOM_DOMAIN" =~ ^[a-zA-Z0-9.-]+$ || "$CUSTOM_DOMAIN" == .* || "$CUSTOM_DOMAIN" == *. || "$CUSTOM_DOMAIN" == *..* ]]; then
  echo "[ERROR] Invalid --domain '${CUSTOM_DOMAIN}': must match ^[a-zA-Z0-9.-]+$." >&2
  exit 1
fi

# Validate --target-dir exists and resolve canonical path (Exit 1)
if [[ ! -d "$TARGET_DIR" ]]; then
  echo "[ERROR] Target directory does not exist: ${TARGET_DIR}" >&2
  exit 1
fi
TARGET_DIR="$(cd "$TARGET_DIR" && pwd)"

# Validate and normalize --build-dir if explicitly provided (Exit 1)
if [[ "$BUILD_DIR_EXPLICIT" == "true" ]]; then
  while [[ "$BUILD_DIR" != "/" && "$BUILD_DIR" == */ ]]; do
    BUILD_DIR="${BUILD_DIR%/}"
  done

  if [[ "$BUILD_DIR" == ".." || "$BUILD_DIR" == ../* || "$BUILD_DIR" == */.. || "$BUILD_DIR" == */../* ]]; then
    echo "[ERROR] Invalid --build-dir '${BUILD_DIR}': path traversal ('..') is not permitted." >&2
    exit 1
  fi

  if [[ "$BUILD_DIR" == /* ]]; then
    if [[ "$BUILD_DIR" == "$TARGET_DIR" ]]; then
      BUILD_DIR="."
    elif [[ "$BUILD_DIR" == "$TARGET_DIR/"* ]]; then
      BUILD_DIR="${BUILD_DIR#${TARGET_DIR}/}"
    else
      echo "[ERROR] Invalid --build-dir '${BUILD_DIR}': absolute paths outside --target-dir are not permitted." >&2
      exit 1
    fi
  fi

  while [[ "$BUILD_DIR" == ./* ]]; do
    BUILD_DIR="${BUILD_DIR#./}"
  done

  if [[ -z "$BUILD_DIR" ]]; then
    BUILD_DIR="."
  fi
fi

# Inspect package.json via strict JSON parser (python3 with node fallback)
inspect_package_json() {
  local pkg_file="$1"
  if command -v python3 >/dev/null 2>&1; then
    python3 - "$pkg_file" <<'PY'
import json
import re
import sys

with open(sys.argv[1], "r", encoding="utf-8") as fh:
    data = json.load(fh)
if not isinstance(data, dict):
    raise ValueError("package.json must be a JSON object")

deps = data.get("dependencies")
dev_deps = data.get("devDependencies")
scripts = data.get("scripts")

has_astro_dep = (
    (isinstance(deps, dict) and "astro" in deps)
    or (isinstance(dev_deps, dict) and "astro" in dev_deps)
)
has_astro_script = isinstance(scripts, dict) and any(
    isinstance(val, str) and re.search(r"(?:^|[\s/;&|])astro(?:\s|$)", val)
    for val in scripts.values()
)
is_astro = "true" if (has_astro_dep or has_astro_script) else "false"

build_cmd = scripts.get("build") if isinstance(scripts, dict) else None
has_build = "true" if (isinstance(build_cmd, str) and build_cmd.strip() != "") else "false"

print(f"{is_astro} {has_build}")
PY
  elif command -v node >/dev/null 2>&1; then
    node -e '
      const fs = require("fs");
      const data = JSON.parse(fs.readFileSync(process.argv[1], "utf8"));
      if (!data || typeof data !== "object" || Array.isArray(data)) {
        throw new Error("package.json must be a JSON object");
      }
      const deps = (data.dependencies && typeof data.dependencies === "object") ? data.dependencies : {};
      const devDeps = (data.devDependencies && typeof data.devDependencies === "object") ? data.devDependencies : {};
      const scripts = (data.scripts && typeof data.scripts === "object") ? data.scripts : {};
      const hasAstroDep = Object.prototype.hasOwnProperty.call(deps, "astro") || Object.prototype.hasOwnProperty.call(devDeps, "astro");
      const hasAstroScript = Object.values(scripts).some((v) => typeof v === "string" && /(?:^|[\s/;&|])astro(?:\s|$)/.test(v));
      const isAstro = (hasAstroDep || hasAstroScript) ? "true" : "false";
      const hasBuild = (typeof scripts.build === "string" && scripts.build.trim().length > 0) ? "true" : "false";
      process.stdout.write(`${isAstro} ${hasBuild}\n`);
    ' "$pkg_file"
  else
    echo "[ERROR] Neither python3 nor node is available to parse package.json." >&2
    exit 3
  fi
}

echo "==> [1/6] Auditing target layout: ${TARGET_DIR}"

IS_NODE_PROJECT="false"
IS_ASTRO="false"
HAS_BUILD_SCRIPT="false"

if [[ -f "${TARGET_DIR}/package.json" ]]; then
  IS_NODE_PROJECT="true"
  if ! PKG_FLAGS="$(inspect_package_json "${TARGET_DIR}/package.json")"; then
    echo "[ERROR] Failed to parse ${TARGET_DIR}/package.json as valid JSON." >&2
    exit 1
  fi
  read -r IS_ASTRO HAS_BUILD_SCRIPT <<< "$PKG_FLAGS"
fi

if [[ "$BUILD_DIR_EXPLICIT" == "false" ]]; then
  if [[ "$IS_ASTRO" == "true" || "$HAS_BUILD_SCRIPT" == "true" ]]; then
    if [[ -d "${TARGET_DIR}/dist" || "$IS_ASTRO" == "true" ]]; then
      BUILD_DIR="dist"
    elif [[ -d "${TARGET_DIR}/build" ]]; then
      BUILD_DIR="build"
    elif [[ -d "${TARGET_DIR}/out" ]]; then
      BUILD_DIR="out"
    else
      BUILD_DIR="dist"
    fi
  elif [[ -f "${TARGET_DIR}/index.html" ]]; then
    BUILD_DIR="."
  elif [[ -f "${TARGET_DIR}/dist/index.html" ]]; then
    BUILD_DIR="dist"
  elif [[ -f "${TARGET_DIR}/build/index.html" ]]; then
    BUILD_DIR="build"
  elif [[ -f "${TARGET_DIR}/out/index.html" ]]; then
    BUILD_DIR="out"
  else
    BUILD_DIR="."
  fi
fi

if [[ "$BUILD_DIR" == "." ]]; then
  INDEX_PATH="${TARGET_DIR}/index.html"
  BUILD_DIR_PATH="${TARGET_DIR}"
else
  INDEX_PATH="${TARGET_DIR}/${BUILD_DIR}/index.html"
  BUILD_DIR_PATH="${TARGET_DIR}/${BUILD_DIR}"
fi

if [[ "$IS_ASTRO" == "true" ]]; then
  PROJECT_TYPE_LABEL="Astro Static Site"
elif [[ "$HAS_BUILD_SCRIPT" == "true" ]]; then
  PROJECT_TYPE_LABEL="Node Static Build (scripts.build)"
elif [[ "$IS_NODE_PROJECT" == "true" ]]; then
  PROJECT_TYPE_LABEL="Static Root Site (package.json without scripts.build)"
else
  PROJECT_TYPE_LABEL="Raw Static HTML"
fi

echo "    Project type : ${PROJECT_TYPE_LABEL}"
echo "    Build output : ${BUILD_DIR}"
echo "    Target GCP ID: ${PROJECT_ID}"
echo "    Target domain: https://${CUSTOM_DOMAIN}"
echo "    Sites embed  : ${ALLOW_SITES_EMBED}"
echo "    Dual-host    : ${KEEP_GH_PAGES}"
echo "    Dry-run      : ${DRY_RUN}"

# Pre-write verification and conditional build
echo "==> [2/6] Verifying static entrypoint and build readiness..."

if [[ "$HAS_BUILD_SCRIPT" == "false" ]]; then
  if [[ ! -f "$INDEX_PATH" ]]; then
    echo "[ERROR] Expected '${BUILD_DIR}/index.html' was not found (and no scripts.build is defined). No files were modified." >&2
    exit 2
  fi
  echo "    Verified static entrypoint exists: ${BUILD_DIR}/index.html"
else
  if [[ "$DRY_RUN" == "true" ]]; then
    if [[ -f "$INDEX_PATH" ]]; then
      echo "    [DRY-RUN] Verified existing build output: ${BUILD_DIR}/index.html"
    elif [[ "$BUILD_DIR_EXPLICIT" == "true" && ! -d "$BUILD_DIR_PATH" && "$BUILD_DIR" != "dist" && "$BUILD_DIR" != "build" && "$BUILD_DIR" != "out" ]]; then
      echo "[ERROR] Explicit --build-dir '${BUILD_DIR}' does not exist and is not a standard build output directory." >&2
      exit 2
    else
      echo "    [DRY-RUN] Unbuilt project with scripts.build detected; live execution would run 'npm run build' before verifying '${BUILD_DIR}/index.html'."
    fi
  else
    if [[ -d "${TARGET_DIR}/.git" && -f "${TARGET_DIR}/.gitmodules" ]]; then
      echo "    Detected .gitmodules; ensuring submodules are initialized..."
      git -C "$TARGET_DIR" submodule update --init --recursive
    fi

    if [[ ! -d "${TARGET_DIR}/node_modules" ]]; then
      echo "    Installing npm dependencies..."
      if [[ -f "${TARGET_DIR}/package-lock.json" ]]; then
        (cd "$TARGET_DIR" && npm ci) || { echo "[ERROR] npm ci failed." >&2; exit 3; }
      else
        (cd "$TARGET_DIR" && npm install) || { echo "[ERROR] npm install failed." >&2; exit 3; }
      fi
    fi

    echo "    Running 'npm run build'..."
    (cd "$TARGET_DIR" && npm run build) || { echo "[ERROR] npm run build failed." >&2; exit 3; }

    if [[ ! -f "$INDEX_PATH" ]]; then
      echo "[ERROR] Expected '${BUILD_DIR}/index.html' was not found after 'npm run build'." >&2
      exit 2
    fi
    echo "    Verified build output entrypoint: ${BUILD_DIR}/index.html"
  fi
fi

# Dry-run path: zero writes, summarize plan and exit 0
if [[ "$DRY_RUN" == "true" ]]; then
  echo "==> [3/6] [DRY-RUN] Dual-host vs cutover plan..."
  if [[ "$KEEP_GH_PAGES" == "true" ]]; then
    echo "    Dual-host active (KEEP_GH_PAGES=true): preserving CNAME and .nojekyll for GitHub Pages."
  else
    echo "    [DRY-RUN] Cutover mode requested (--cutover-remove-gh-pages --confirm-dns-verified):"
    FOUND_GH_FILES="false"
    for gh_file in "CNAME" "public/CNAME" ".nojekyll" "public/.nojekyll"; do
      if [[ -f "${TARGET_DIR}/${gh_file}" ]]; then
        echo "      - Would archive and remove ${gh_file}"
        FOUND_GH_FILES="true"
      fi
    done
    if [[ "$FOUND_GH_FILES" == "false" ]]; then
      echo "      - No CNAME or .nojekyll files present to archive/remove."
    fi
  fi

  echo "==> [4/6] [DRY-RUN] Planned configuration writes (none written to disk):"
  echo "    - Would write ${TARGET_DIR}/.firebaserc (default project: ${PROJECT_ID})"
  if [[ "$ALLOW_SITES_EMBED" == "true" ]]; then
    echo "    - Would write ${TARGET_DIR}/firebase.json (public: ${BUILD_DIR}, ** and /buy/** frame-ancestors 'self', 7 showcase routes allow Google Sites framing)"
  else
    echo "    - Would write ${TARGET_DIR}/firebase.json (public: ${BUILD_DIR}, strict frame-ancestors 'self' on ** and /buy/**)"
  fi
  echo "    - Would write ${TARGET_DIR}/.github/workflows/google-firebase-deploy.yml (node-version: 22, gated on workflow_dispatch || vars.ENABLE_FIREBASE_DEPLOY == 'true')"
  echo "    - Would ensure .firebase/ and .migration_backup/ in ${TARGET_DIR}/.gitignore"

  echo "==> [5/6] [DRY-RUN] Verification summary:"
  if [[ -d "$BUILD_DIR_PATH" ]]; then
    FILE_COUNT="$(find "$BUILD_DIR_PATH" -type f | wc -l | tr -d ' ')"
    echo "    ${FILE_COUNT} files inspected in '${BUILD_DIR}/'."
  fi

  echo "==> [6/6] [DRY-RUN] Execution mode: ${MODE}"
  if [[ "$MODE" == "preview" ]]; then
    echo "    [DRY-RUN] Would run: npx --yes firebase-tools hosting:channel:deploy preview --project ${PROJECT_ID}"
  elif [[ "$MODE" == "deploy" ]]; then
    echo "    [DRY-RUN] Would run: npx --yes firebase-tools deploy --only hosting --project ${PROJECT_ID}"
  else
    echo "    [DRY-RUN] Dry-run completed cleanly with zero filesystem writes."
  fi
  exit 0
fi

# Live writes below (all pre-write safety checks have passed)
echo "==> [3/6] Handling GitHub Pages files (dual-host vs cutover)..."
if [[ "$KEEP_GH_PAGES" == "true" ]]; then
  echo "    Dual-host active (KEEP_GH_PAGES=true): preserving CNAME and .nojekyll for GitHub Pages."
else
  GH_FILES_TO_REMOVE=()
  for gh_file in "CNAME" "public/CNAME" ".nojekyll" "public/.nojekyll"; do
    if [[ -f "${TARGET_DIR}/${gh_file}" ]]; then
      GH_FILES_TO_REMOVE+=("$gh_file")
    fi
  done

  if [[ ${#GH_FILES_TO_REMOVE[@]} -gt 0 ]]; then
    BACKUP_DIR="${TARGET_DIR}/.migration_backup/$(date +%Y%m%d_%H%M%S)"
    mkdir -p "$BACKUP_DIR"
    for gh_file in "${GH_FILES_TO_REMOVE[@]}"; do
      mkdir -p "${BACKUP_DIR}/$(dirname "$gh_file")"
      cp -p "${TARGET_DIR}/${gh_file}" "${BACKUP_DIR}/${gh_file}"
      rm -f "${TARGET_DIR}/${gh_file}"
      echo "    Archived and removed ${gh_file} -> ${BACKUP_DIR}/${gh_file}"
    done
  else
    echo "    Cutover mode active: CNAME and .nojekyll already absent (idempotent no-op)."
  fi
fi

# Update .gitignore idempotently
if [[ -f "${TARGET_DIR}/.gitignore" ]]; then
  grep -qxF ".firebase/" "${TARGET_DIR}/.gitignore" || echo ".firebase/" >> "${TARGET_DIR}/.gitignore"
  grep -qxF ".migration_backup/" "${TARGET_DIR}/.gitignore" || echo ".migration_backup/" >> "${TARGET_DIR}/.gitignore"
else
  printf ".firebase/\n.migration_backup/\n" > "${TARGET_DIR}/.gitignore"
fi

echo "==> [4/6] Writing .firebaserc and firebase.json..."

write_firebase_configs() {
  local target_dir="$1"
  local project_id="$2"
  local build_dir="$3"
  local allow_sites_embed="$4"
  local is_astro="$5"

  if command -v python3 >/dev/null 2>&1; then
    python3 - "$target_dir" "$project_id" "$build_dir" "$allow_sites_embed" "$is_astro" <<'PY'
import json
import os
import sys

target_dir, project_id, build_dir, allow_sites_embed, is_astro = sys.argv[1:6]

firebaserc = {
    "projects": {
        "default": project_id,
    }
}

strict_csp_self = (
    "default-src 'none'; script-src 'self'; style-src 'self'; "
    "img-src 'self' data:; font-src 'self'; connect-src 'none'; "
    "base-uri 'none'; form-action 'none'; frame-ancestors 'self';"
)
showcase_csp_sites = (
    "default-src 'none'; script-src 'self'; style-src 'self'; "
    "img-src 'self' data:; font-src 'self'; connect-src 'none'; "
    "base-uri 'none'; form-action 'none'; "
    "frame-ancestors 'self' https://sites.google.com https://*.google.com;"
)

headers = [
    {
        "source": "**",
        "headers": [
            {
                "key": "Strict-Transport-Security",
                "value": "max-age=63072000; includeSubDomains; preload",
            },
            {
                "key": "X-Content-Type-Options",
                "value": "nosniff",
            },
            {
                "key": "Referrer-Policy",
                "value": "strict-origin-when-cross-origin",
            },
            {
                "key": "Permissions-Policy",
                "value": "accelerometer=(), camera=(), geolocation=(), gyroscope=(), magnetometer=(), microphone=(), payment=(), usb=()",
            },
            {
                "key": "Content-Security-Policy",
                "value": strict_csp_self,
            },
        ],
    }
]

if allow_sites_embed == "true":
    for route in (
        "/autonomy-lab/**",
        "/tomography-arena/**",
        "/poetic-resonance/**",
        "/gam1-biomechanics/**",
        "/edge-stack/**",
        "/slides/**",
        "/zoe/**",
    ):
        headers.append(
            {
                "source": route,
                "headers": [
                    {
                        "key": "Content-Security-Policy",
                        "value": showcase_csp_sites,
                    }
                ],
            }
        )

headers.append(
    {
        "source": "/buy/**",
        "headers": [
            {
                "key": "Content-Security-Policy",
                "value": strict_csp_self,
            }
        ],
    }
)

clean_urls = is_astro == "true"
trailing_slash = not clean_urls

firebase_json = {
    "hosting": {
        "public": build_dir,
        "ignore": [
            "firebase.json",
            ".firebaserc",
            "**/.*",
            ".git/**",
            ".github/**",
            "node_modules/**",
            "**/node_modules/**",
            ".migration_backup/**",
            "tests/**",
            "*.py",
            "**/*.py",
            "SHA256SUMS.site",
            "reseal.py",
            ".github-tos-audit.json",
            "package.json",
            "package-lock.json",
            "CNAME",
        ],
        "cleanUrls": clean_urls,
        "trailingSlash": trailing_slash,
        "headers": headers,
    }
}

with open(os.path.join(target_dir, ".firebaserc"), "w", encoding="utf-8") as fh:
    json.dump(firebaserc, fh, indent=2)
    fh.write("\n")

with open(os.path.join(target_dir, "firebase.json"), "w", encoding="utf-8") as fh:
    json.dump(firebase_json, fh, indent=2)
    fh.write("\n")
PY
  elif command -v node >/dev/null 2>&1; then
    node -e '
      const fs = require("fs");
      const path = require("path");
      const [targetDir, projectId, buildDir, allowSitesEmbed, isAstro] = process.argv.slice(1);
      const firebaserc = { projects: { default: projectId } };
      const strictCspSelf = "default-src \x27none\x27; script-src \x27self\x27; style-src \x27self\x27; img-src \x27self\x27 data:; font-src \x27self\x27; connect-src \x27none\x27; base-uri \x27none\x27; form-action \x27none\x27; frame-ancestors \x27self\x27;";
      const showcaseCspSites = "default-src \x27none\x27; script-src \x27self\x27; style-src \x27self\x27; img-src \x27self\x27 data:; font-src \x27self\x27; connect-src \x27none\x27; base-uri \x27none\x27; form-action \x27none\x27; frame-ancestors \x27self\x27 https://sites.google.com https://*.google.com;";
      const headers = [
        {
          source: "**",
          headers: [
            { key: "Strict-Transport-Security", value: "max-age=63072000; includeSubDomains; preload" },
            { key: "X-Content-Type-Options", value: "nosniff" },
            { key: "Referrer-Policy", value: "strict-origin-when-cross-origin" },
            { key: "Permissions-Policy", value: "accelerometer=(), camera=(), geolocation=(), gyroscope=(), magnetometer=(), microphone=(), payment=(), usb=()" },
            { key: "Content-Security-Policy", value: strictCspSelf }
          ]
        }
      ];
      if (allowSitesEmbed === "true") {
        for (const route of ["/autonomy-lab/**", "/tomography-arena/**", "/poetic-resonance/**", "/gam1-biomechanics/**", "/edge-stack/**", "/slides/**", "/zoe/**"]) {
          headers.push({
            source: route,
            headers: [{ key: "Content-Security-Policy", value: showcaseCspSites }]
          });
        }
      }
      headers.push({
        source: "/buy/**",
        headers: [{ key: "Content-Security-Policy", value: strictCspSelf }]
      });
      const cleanUrls = isAstro === "true";
      const firebaseJson = {
        hosting: {
          public: buildDir,
          ignore: [
            "firebase.json",
            ".firebaserc",
            "**/.*",
            ".git/**",
            ".github/**",
            "node_modules/**",
            "**/node_modules/**",
            ".migration_backup/**",
            "tests/**",
            "*.py",
            "**/*.py",
            "SHA256SUMS.site",
            "reseal.py",
            ".github-tos-audit.json",
            "package.json",
            "package-lock.json",
            "CNAME"
          ],
          cleanUrls,
          trailingSlash: !cleanUrls,
          headers
        }
      };
      fs.writeFileSync(path.join(targetDir, ".firebaserc"), JSON.stringify(firebaserc, null, 2) + "\n", "utf8");
      fs.writeFileSync(path.join(targetDir, "firebase.json"), JSON.stringify(firebaseJson, null, 2) + "\n", "utf8");
    ' "$target_dir" "$project_id" "$build_dir" "$allow_sites_embed" "$is_astro"
  else
    echo "[ERROR] Neither python3 nor node is available to write JSON config files." >&2
    exit 3
  fi
}

write_firebase_configs "$TARGET_DIR" "$PROJECT_ID" "$BUILD_DIR" "$ALLOW_SITES_EMBED" "$IS_ASTRO"
echo "    Wrote .firebaserc and firebase.json."

echo "==> [5/6] Writing safe GitHub Actions workflow (.github/workflows/google-firebase-deploy.yml)..."
mkdir -p "${TARGET_DIR}/.github/workflows"

cat > "${TARGET_DIR}/.github/workflows/google-firebase-deploy.yml" <<EOF
name: Deploy Site to Google Firebase Hosting

on:
  push:
    branches:
      - main
  workflow_dispatch:

permissions:
  contents: read

jobs:
  build_and_deploy:
    runs-on: ubuntu-latest
    if: \${{ github.event_name == 'workflow_dispatch' || vars.ENABLE_FIREBASE_DEPLOY == 'true' }}
    steps:
      - name: Checkout repository and submodules
        uses: actions/checkout@v4
        with:
          submodules: recursive

      - name: Setup Node.js LTS
        uses: actions/setup-node@v4
        with:
          node-version: "22"

      - name: Install dependencies and build static site if build script exists
        run: |
          if [ -f package.json ]; then
            HAS_BUILD=\$(node -e 'const fs = require("fs"); const pkg = JSON.parse(fs.readFileSync("package.json", "utf8")); process.stdout.write(Boolean(pkg.scripts && typeof pkg.scripts.build === "string" && pkg.scripts.build.trim().length > 0) ? "true" : "false");')
            if [ "\$HAS_BUILD" = "true" ]; then
              if [ -f package-lock.json ]; then
                npm ci
              else
                npm install
              fi
              npm run build
            else
              echo "package.json has no scripts.build; skipping npm install and build."
            fi
          else
            echo "No package.json detected; serving static root directly."
          fi

      - name: Deploy to Google Firebase Hosting Live Channel
        uses: FirebaseExtended/action-hosting-deploy@v0
        with:
          repoToken: \${{ secrets.GITHUB_TOKEN }}
          firebaseServiceAccount: \${{ secrets.FIREBASE_SERVICE_ACCOUNT }}
          channelId: live
          projectId: ${PROJECT_ID}
EOF

echo "    Wrote .github/workflows/google-firebase-deploy.yml."

echo "==> [6/6] Verification and execution..."
FILE_COUNT="$(find "$BUILD_DIR_PATH" -type f | wc -l | tr -d ' ')"
echo "    Build verified: ${FILE_COUNT} files ready in '${BUILD_DIR}/' (found index.html)."

if [[ "$MODE" == "preview" ]]; then
  echo "==> Deploying Firebase Hosting preview channel..."
  (cd "$TARGET_DIR" && npx --yes firebase-tools hosting:channel:deploy preview --project "${PROJECT_ID}") || {
    echo "[ERROR] Firebase Hosting preview deployment failed." >&2
    exit 3
  }
elif [[ "$MODE" == "deploy" ]]; then
  echo "==> Deploying Firebase Hosting production live channel..."
  (cd "$TARGET_DIR" && npx --yes firebase-tools deploy --only hosting --project "${PROJECT_ID}") || {
    echo "[ERROR] Firebase Hosting production deployment failed." >&2
    exit 3
  }
else
  cat <<EOF

================================================================================
Google Hosting preparation complete (${CUSTOM_DOMAIN}).

Next steps:
  1. Authenticate once with Firebase CLI:
       npx firebase-tools login
  2. Create project if not yet created:
       npx firebase-tools projects:create ${PROJECT_ID}
  3. Deploy a Firebase preview channel and verify headers:
       $0 --target-dir "${TARGET_DIR}" --project ${PROJECT_ID} --domain ${CUSTOM_DOMAIN} --preview
  4. Deploy to production hosting:
       $0 --target-dir "${TARGET_DIR}" --project ${PROJECT_ID} --domain ${CUSTOM_DOMAIN} --deploy
================================================================================
EOF
fi
