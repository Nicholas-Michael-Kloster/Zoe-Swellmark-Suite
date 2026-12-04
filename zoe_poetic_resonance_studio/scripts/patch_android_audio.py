#!/usr/bin/env python3
"""Idempotently patches Tauri v2 generated Android files for WebAudio + getUserMedia microphone capture.

Android WebView requires TWO independent permission grants for live voice prosody:
1. OS Manifest declarations (`RECORD_AUDIO`, `MODIFY_AUDIO_SETTINGS`, `INTERNET`) + runtime permission grant.
2. `WebChromeClient.onPermissionRequest` granting `PermissionRequest.RESOURCE_AUDIO_CAPTURE` inside `MainActivity.kt`.

Run after `npx tauri android init` (automatically invoked by `npm run android:init`).
"""

from pathlib import Path
import sys

MANIFEST_PATH = Path("src-tauri/gen/android/app/src/main/AndroidManifest.xml")
JAVA_ROOT = Path("src-tauri/gen/android/app/src/main/java")

REQUIRED_PERMISSIONS = [
    '<uses-permission android:name="android.permission.INTERNET" />',
    '<uses-permission android:name="android.permission.RECORD_AUDIO" />',
    '<uses-permission android:name="android.permission.MODIFY_AUDIO_SETTINGS" />',
]


def patch_manifest() -> None:
    if not MANIFEST_PATH.exists():
        print(f"[skip] {MANIFEST_PATH} not found. Run `npx tauri android init` first.")
        sys.exit(0)

    xml = MANIFEST_PATH.read_text(encoding="utf-8")
    additions = [perm for perm in REQUIRED_PERMISSIONS if perm.split('"')[1] not in xml]
    if additions:
        anchor = "<application"
        block = "\n    ".join(additions) + "\n\n    "
        xml = xml.replace(anchor, block + anchor, 1)
        MANIFEST_PATH.write_text(xml, encoding="utf-8")
        print(f"[ok] Patched {MANIFEST_PATH} with {len(additions)} audio permission(s).")
    else:
        print(f"[ok] {MANIFEST_PATH} already contains RECORD_AUDIO and MODIFY_AUDIO_SETTINGS.")


def patch_main_activity() -> None:
    if not JAVA_ROOT.exists():
        return
    activities = list(JAVA_ROOT.rglob("MainActivity.kt"))
    if not activities:
        print("[warn] MainActivity.kt not found under src-tauri/gen/android.")
        return

    kt_path = activities[0]
    src = kt_path.read_text(encoding="utf-8")
    if "RECORD_AUDIO" in src and "MODE_IN_COMMUNICATION" in src:
        print(f"[ok] {kt_path} already patched for runtime audio capture.")
        return

    pkg_line = next((line for line in src.splitlines() if line.startswith("package ")), "package com.nuclide.poeticresonance")
    patched = f"""{pkg_line}

import android.Manifest
import android.content.Context
import android.content.pm.PackageManager
import android.media.AudioManager
import android.os.Bundle
import android.webkit.PermissionRequest
import android.webkit.WebChromeClient
import android.webkit.WebView
import androidx.core.app.ActivityCompat
import androidx.core.content.ContextCompat

class MainActivity : TauriActivity() {{
    override fun onCreate(savedInstanceState: Bundle?) {{
        super.onCreate(savedInstanceState)

        if (ContextCompat.checkSelfPermission(this, Manifest.permission.RECORD_AUDIO)
            != PackageManager.PERMISSION_GRANTED
        ) {{
            ActivityCompat.requestPermissions(
                this,
                arrayOf(Manifest.permission.RECORD_AUDIO, Manifest.permission.MODIFY_AUDIO_SETTINGS),
                1001
            )
        }}

        val audioManager = getSystemService(Context.AUDIO_SERVICE) as? AudioManager
        audioManager?.mode = AudioManager.MODE_IN_COMMUNICATION
    }}

    override fun onWebViewCreate(webView: WebView) {{
        super.onWebViewCreate(webView)
        webView.settings.mediaPlaybackRequiresUserGesture = false
        val defaultChrome = webView.webChromeClient
        webView.webChromeClient = object : WebChromeClient() {{
            override fun onPermissionRequest(request: PermissionRequest) {{
                runOnUiThread {{
                    val resources = request.resources.filter {{
                        it == PermissionRequest.RESOURCE_AUDIO_CAPTURE
                    }}.toTypedArray()
                    if (resources.isNotEmpty()) {{
                        request.grant(resources)
                    }} else {{
                        defaultChrome?.onPermissionRequest(request) ?: request.deny()
                    }}
                }}
            }}
        }}
    }}
}}
"""
    kt_path.write_text(patched, encoding="utf-8")
    print(f"[ok] Patched {kt_path} with two-layer Android WebView audio bridge.")


if __name__ == "__main__":
    patch_manifest()
    patch_main_activity()
